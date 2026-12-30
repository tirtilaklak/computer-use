"""Recount WebArena-Pro task transitions and prepare a two-reader study. No network."""
import argparse
import csv
import io
import json
import secrets
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
FIELDS = ("episode_labels", "episode_unique", "published_labels", "published_unique")
ADDED = {41, 64, 65, 68, 77, 94, 95, 169, 214}
LOST = {90, 131, 152, 228, 235, 240, 257}


def require(test, detail):
    if not test:
        raise ValueError(detail)


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def render(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def change(a, b, minimum=2):
    return ("keep" if b >= minimum else "leave") if a >= minimum else (
        "enter" if b >= minimum else "out")


def recount():
    rows = read(DATA / "observations.csv")
    tasks, episodes = defaultdict(list), defaultdict(list)
    models = {r["model"] for r in rows}
    for r in rows:
        tasks[int(r["task"])].append(r)
        episodes[r["episode"]].append(r)
    require((len(tasks), len(models), len(episodes)) == (300, 9, 2489), "panel")
    for sig, group in episodes.items():
        require(len({tuple(r[k] for k in ("task", "domain", "episode_band",
                                          "selected_band", "move")) for r in group}) == 1, sig)
    counts, transitions = {}, []
    for t, group in sorted(tasks.items()):
        require(len(group) == 9 and {r["model"] for r in group} == models, t)
        nums = []
        for band in ("episode_band", "selected_band"):
            ids = [r["episode"] for r in group if r[band] == "full"]
            nums.extend((len(ids), len(set(ids))))
        counts[t] = nums
        a, b, c, d = nums
        transitions.append(dict(task=f"{t:03}", domain=group[0]["domain"], **dict(zip(FIELDS, nums)),
                                score_labels=change(a, c), score_unique=change(b, d),
                                identity_episode=change(a, b), identity_published=change(c, d),
                                both=change(a, d), first_example=change(b, d, 1)))
    require(counts == {int(r["task"]): [int(r[k]) for k in FIELDS]
                       for r in read(DATA / "tasks.csv")}, "task disagreement")
    require([sum(col) for col in zip(*counts.values())] == [541, 490, 585, 531], "total")
    sensitivity = []
    for m in range(1, 10):
        a, b, c, d = [{t for t, nums in counts.items() if nums[i] >= m} for i in range(4)]
        if m == 1:
            require(d - b == ADDED and not b - d, "additions")
        if m == 2:
            require(c - d == a - d == LOST and d - a == {41, 64, 77, 169, 214}, "turnover")
        result = dict(minimum=m, **dict(zip(FIELDS, map(len, (a, b, c, d)))),
                      common=len(a & d), only_episode_labels=len(a-d),
                      only_published_unique=len(d-a), changed=len(a ^ d), net=len(d)-len(a))
        sensitivity.append(result)
    require(sensitivity == [{k: int(v) for k, v in r.items()}
                            for r in read(DATA / "thresholds.csv")], "thresholds")
    witness = read(DATA / "witness.csv")
    checked = {(int(r["task"]), r["model"], r["identity"]) for r in witness}
    for t in LOST:
        copies = [r for r in witness if int(r["task"]) == t]
        require(len(copies) == 2 and len({(r["members"], r["bytes"], r["identity"])
                                          for r in copies}) == 1, t)
    require(len(checked) == len(witness) == 14 and checked ==
            {(t, r["model"], r["episode"]) for t in LOST for r in tasks[t]
             if r["selected_band"] == "full"}, "witness mismatch")
    require(sum(int(r["members"]) for r in witness) == 2 * 535 and
            {int(r["members"]) for r in witness if r["task"] == "90"} == {95}, "file counts")
    require(counts[64] == [0, 0, 8, 7] and counts[84] == [4, 3, 3, 2] and counts[90] == [2, 1, 2, 1], "examples")
    require([(r["task"], r["model"], r["selected_band"]) for r in rows
             if r["episode_band"] == "full" and r["selected_band"] != "full"] ==
            [("84", "gemma-4-31b-it", "zero")], "loss")
    return transitions, episodes


def match(episodes):
    # Canonical model is the first label in lexical order for a shared episode.
    records = []
    for sig, group in sorted(episodes.items()):
        r = min(group, key=lambda x: x["model"])
        records.append(dict(task=r["task"].zfill(3), model=r["model"], line=r["line"],
                            aliases="|".join(sorted(x["model"] for x in group)), episode=sig,
                            domain=r["domain"], before=r["episode_band"], after=r["selected_band"],
                            movement=r["move"], new_task_pass=int(int(r["task"]) in ADDED
                                                              and r["selected_band"] == "full")))
    moving = [r for r in records if r["movement"] != "0"]
    stable = [r for r in records if r["movement"] == "0"]
    crossings = [r for r in moving if "full" in (r["before"], r["after"])]
    additions = [r for r in moving if r["new_task_pass"]]
    for subset, n, labels in [(moving, 118, 134), (crossings, 43, 46), (additions, 27, 30)]:
        require(len(subset) == n and sum(len(episodes[r["episode"]]) for r in subset) == labels,
                "sample size")
    require(len({r["task"] for r in moving}) == 36, "changed tasks")
    sample = []
    for i, case in enumerate(moving, 1):
        options = [s for s in stable if all(s[k] == case[k] for k in ("domain", "model", "before"))]
        require(options, case["episode"])
        control = min(options, key=lambda s: sha256((case["episode"] + s["episode"]).encode()).digest())
        stable.remove(control)
        for role, record in (("changed", case), ("stable", control)):
            sample.append(dict(pair=i, role=role, **record))
    return sample


def packet(sample, dest, inputs=None):
    """Random IDs are local to one review. Only the coordinator gets the crosswalk."""
    require(HERE.parent not in (dest.resolve(), *dest.resolve().parents), "use a private path outside checkout")
    key = []
    if inputs:
        import sys
        sys.path.insert(0, str(HERE.parent / "audit"))
        from source import catalog, PublicFiles
        catalog_rows, _ = catalog(PublicFiles(inputs, True))
    for row in sample:
        case = secrets.token_hex(12)
        root = "test/{model}/task-{task}/".format(**row)
        prefix = root + "episode/"
        extra = dict(archive="archives/test/" + row["model"] + ".tar",
                     goal=prefix + "goal_object.pkl.gz")
        if inputs:
            index, line, parts = catalog_rows[root]
            n = index["n_steps"]
            require(line == int(row["line"]), prefix)
            for kind, name in (("goal", "goal_object.pkl.gz"), ("screen", f"screenshot_step_{n}.png")):
                lo, hi, digest = parts["episode/" + name]
                extra[kind] = prefix + name
                extra[kind + "_range"] = f"{lo}-{hi}"
                extra[kind + "_sha256"] = digest
        key.append(dict(case=case, **row, **extra))
    dest.mkdir(mode=0o700, exist_ok=False)
    (dest / "coordinator.csv").write_bytes(render(key))
    for name in ("reader-a", "reader-b"):
        order = [dict(case=r["case"], verdict="", evidence_pointer="", reason="") for r in key]
        secrets.SystemRandom().shuffle(order)
        (dest / (name + ".csv")).write_bytes(render(order))


def compare(dest):
    key = read(dest / "coordinator.csv")
    ids = {r["case"] for r in key}
    require(len(ids) == len(key) == 236, "key")
    readers = []
    for name in ("reader-a", "reader-b"):
        rows = read(dest / (name + ".csv"))
        require(len(rows) == len(ids) and {r["case"] for r in rows} == ids, name)
        require(all(r["verdict"] in {"met", "unmet", "unclear"} and r["reason"].strip()
                    and r["evidence_pointer"].strip() for r in rows), "incomplete " + name)
        readers.append({r["case"]: r["verdict"] for r in rows})
    pairs = [(readers[0][k], readers[1][k]) for k in sorted(ids)]
    print("Exact agreement", sum(a == b for a, b in pairs), "/", len(ids))
    print("Adjudicate", *[k for k, (a, b) in zip(sorted(ids), pairs) if a != b or a == "unclear"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--packet", type=Path)
    parser.add_argument("--inputs", type=Path, help="existing verified source cache for exact member ranges")
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    transitions, episodes = recount()
    sample = match(episodes)
    for filename, records in [("transitions.csv", transitions), ("sample.csv", sample)]:
        path = HERE / filename
        if args.write:
            path.write_bytes(render(records))
        require(path.read_bytes() == render(records), filename)
    print("300 tasks, 9 minimums, 118 changed and 118 stable episodes verified")
    if args.packet:
        packet(sample, args.packet, args.inputs)
    if args.compare:
        compare(args.compare)
