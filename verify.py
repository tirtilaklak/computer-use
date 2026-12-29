"""Replay the published tables offline. Use --inputs for a source-level check."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "audit"))
import analyze
import derive
import source
import targets
import witness

# Trust the reviewed checkout. No checksum list in a data or cache directory
# can authorize a different release, a different score, or a different output.
REVISION = "4cd87da65623ce92a9bfe5de5f38a2f8b88837d7"
DATASET = "WebArena-Pro/neurips_2026_traces_generic_agent"
ANCHOR = "2de2bb7bfb68c3679d22ce4e46ccb6c3e5781640f97e192f6c67946a774bdfc8"
PINS = {
    "observations.csv": "83595ab35b70273b3fdd0d2530382324cd7dfba4c43fd861e9de93fbdcc18d7b",
    "tasks.csv": "da00a6bfd4a49450b62922972013d63315e4dc4d5e6ded4e764ce9bb73e39638",
    "thresholds.csv": "1d5be65abfe2e29ed8cce8f6ca7c4e6cf585bdad281f1f2c5addb13aa46391f8",
    "results.json": "6c78a42ed203d90268052eeeb7e7006b72112fdee5f10127add5cd9e39a464f6",
    "targets.csv": "3fce7938701d6af01efaae2e26cbc20e1ccc903f9df990fcf8e0db37327e862d",
    "witness.csv": "930f0b20354e5ae8d2bed896ac5310f8af68310d08d612be0e759f1219947426",
}
# Sorted (task, model, episode score, interim score, selected score) tuples.
# The CSV alone cannot detect a change to a partial score that preserves ranks.
SCORES = {
    "changes": "6b9a9e402ae729f072614d2cab388b74352f27ed9dca06702d9a73b51cdf4b3c",
    "all": "4bd5b2cbaa74dea7174551c00c0769e02a8848a684feeb4967eb8121a148ffd0",
}
TASK_IDS = "03056cdb9a226b24dc71d59a35423b05d63b3bf3ce731092f5a84b10ac314240"
GAINS = {41: 3, 47: 2, 64: 8, 65: 1, 68: 1, 73: 1, 77: 8, 86: 1, 89: 1,
         94: 1, 95: 1, 123: 1, 128: 2, 169: 5, 178: 1, 194: 2, 214: 2, 229: 2, 231: 2}
LEAVE = [90, 131, 152, 228, 235, 240, 257]
ENTER = [41, 64, 77, 169, 214]
SAMPLE = {
    "test/gemma-4-26b-a4b-it/task-073/": (0, 1, [(2, "judge_transport_repair", 0, 1),
                                                  (1, "offline_v060", 1, 1)]),
    "test/claude-opus-4.7/task-041/": (0, 0, [(1, "offline_v060", 0, 0)]),
    "test/qwen3.8-27b/task-420/": (0, 0, []),
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path):
    actual = sha256(path.read_bytes()).hexdigest()
    check(actual == PINS[path.name], f"SHA-256 mismatch for {path.name} ({actual})")


def release():
    check((source.ANCHOR, source.REVISION, source.DATASET, source.ROOT) ==
          (ANCHOR, REVISION, DATASET, f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/"),
          "unexpected source release or checksum anchor")


def check_panel(rows):
    """Check identifiers, duplicates, and transitions before trusting aggregate counts."""
    tasks = sorted({r["task"] for r in rows})
    check(sha256(",".join(map(str, tasks)).encode()).hexdigest() == TASK_IDS, "task IDs")
    models = {r["model"] for r in rows}
    check(len(models) == 9 and len(rows) == 2700, "incomplete panel")
    check([(r["task"], r["model"]) for r in rows] ==
          [(t, m) for t in tasks for m in sorted(models)], "task and model order")
    copies = defaultdict(list)
    gains, losses = Counter(), []
    for row in rows:
        task = row["task"]
        check(1 <= row["line"] <= len(tasks) and tasks[row["line"] - 1] == task,
              f"index line for task {task}")
        copies[row["episode"]].append(row)
        old, new = row["episode_band"], row["selected_band"]
        if old != "full" and new == "full":
            gains[task] += 1
        if old == "full" and new != "full":
            losses.append((task, row["model"]))
    check(gains == GAINS, "full-credit gains by task")
    check(losses == [(84, "gemma-4-31b-it")], "full-credit loss")
    check(Counter(map(len, copies.values())) == {1: 2278, 2: 211}, "episode multiplicities")
    for group in copies.values():
        if len(group) == 2:
            a, b = group
            check((a["model"], b["model"]) ==
                  ("gemini-3.1-pro-preview", "gemini-3.1-pro-preview-omni")
                  and dict(a, model=b["model"]) == b, f"conflicting copies for task {a['task']}")


def check_tables(rows, report, data):
    """Count passes using sets, independently of the publication's report functions."""
    labels = defaultdict(set)
    unique = defaultdict(set)
    for row in rows:
        for stage in ("episode", "selected"):
            if row[stage + "_band"] == "full":
                labels[stage, row["task"]].add(row["model"])
                unique[stage, row["task"]].add(row["episode"])
    tasks = {r["task"] for r in rows}
    counts = {task: tuple(len(table[stage, task]) for stage in ("episode", "selected")
                          for table in (labels, unique)) for task in tasks}
    check(tuple(map(sum, zip(*counts.values()))) == (541, 490, 585, 531), "pass totals")
    check(len(report["screen"]) == 9, "missing threshold")
    for k, screen in enumerate(report["screen"], 1):
        groups = [{task for task in tasks if counts[task][i] >= k} for i in range(4)]
        before, after = groups[0], groups[3]
        check(screen["minimum"] == k and
              [screen[key] for key in ("episode_labels", "episode_unique", "published_labels",
                                       "published_unique")] == list(map(len, groups)) and
              screen["leave"] == sorted(before - after) and screen["enter"] == sorted(after - before),
              f"threshold {k} counts or task lists")
    two = report["screen"][1]
    check((two["leave"], two["enter"]) == (LEAVE, ENTER), "two-pass task lists")
    comparisons = report["comparisons"]["labels"]
    check((comparisons["credit_reversal"], comparisons["pass_reversal"],
           comparisons["reversal_tasks"]) == (29, 0, [94, 229, 413, 415, 417]), "reversals")
    with (data / "targets.csv").open(encoding="utf-8", newline="") as f:
        target_ids = [int(r["task"]) for r in csv.DictReader(f)]
    regraded = Counter(r["task"] for r in rows if r["method"] == "offline_v060_regrade")
    check(len(target_ids) == 35 and target_ids == sorted(regraded) and
          set(regraded.values()) == {9}, "evaluation target coverage")
    with (data / "witness.csv").open(encoding="utf-8", newline="") as f:
        recorded = [(int(r["task"]), r["model"], r["identity"]) for r in csv.DictReader(f)]
    evidence = [(r["task"], r["model"], r["episode"]) for r in rows
                if r["selected_band"] == "full" and counts[r["task"]][2:] == (2, 1)]
    check(len(recorded) == 14 and sorted(recorded) == evidence and
          sorted({t for t, _, _ in evidence}) == LEAVE, "episode witnesses")


def replay(data):
    release()
    for name in PINS:
        pinned(data / name)
    rows = analyze.read_rows(data / "observations.csv")
    check_panel(rows)
    with TemporaryDirectory() as temp:
        out = Path(temp)
        analyze.save(rows, out)
        for name in ("tasks.csv", "thresholds.csv", "results.json"):
            pinned(out / name)
        report = json.loads((out / "results.json").read_bytes())
        check_tables(rows, report, data)
    summary = report["sensitivity"]["all"]
    two = report["screen"][1]
    print(f"Offline replay passed. {len(rows):,} labels, {summary['unique']:,} distinct episodes, "
          f"{summary['tasks']} tasks.")
    print(f"Full credit went from {summary['early']} to {summary['published']} labels "
          f"(+{summary['added']}, -{summary['removed']}).")
    print(f"At least two passes qualified {two['episode_labels']} tasks by episode labels "
          f"and {two['published_unique']} by distinct episodes at published scores.")
    print(f"Tasks {two['leave']} left the set. Tasks {two['enter']} entered.")
    return rows


def check_sample(store):
    records, lengths = source.catalog(store)
    for root, expected in SAMPLE.items():
        row, _, parts = records[root]
        docs = source.recover(store, root, records[root], lengths[row["model"]])
        early, late = docs[source.EARLY], docs[source.LATEST]
        before, after = derive.grade(early["cum_reward"]), derive.grade(late["cum_reward"])
        check(early["n_steps"] == late["n_steps"] == row["n_steps"] and
              after == row["reward"], f"summary mismatch for {root}")
        events = derive.verify_events(root, row, parts, docs)
        check((before, after, events) == expected, f"sample mismatch for {root}")


def check_scores(raw, subset, rows):
    scores = [(r["task"], r["model"], r["old"], r["adjusted"], r["new"]) for r in raw]
    check(derive.signature(scores) == SCORES[subset], f"numeric scores for {subset}")
    if subset == "all":
        with TemporaryDirectory() as temp:
            path = Path(temp) / "observations.csv"
            derive.export(path, list(derive.transform(raw)))
            pinned(path)
    else:
        # Ranks require all nine scores, including unchanged records.
        expected = {(r["task"], r["model"]): r for r in rows if r["corrections"] != "none"}
        for r in raw:
            key = r["task"], r["model"]
            obs = expected.pop(key)
            projection = {k: v for k, v in r.items() if k not in ("old", "adjusted", "new", "steps")}
            projection.update(episode_band=derive.band(r["old"]), interim_band=derive.band(r["adjusted"]),
                              selected_band=derive.band(r["new"]), move=derive.sign(r["old"], r["new"]))
            check(all(obs[k] == v for k, v in projection.items()), f"corrected row {key}")
        check(not expected and len(raw) == 349, "corrected records")


def verify_inputs(rows, cache, subset, online=False, target_dir=None, byte_check=False):
    release()
    if online:
        cache.mkdir(parents=True, exist_ok=True)
    store = source.PublicFiles(cache, offline=not online)
    if subset == "sample":
        check_sample(store)
        print("Source sample passed. 3 pairs and 3 correction receipts.")
        return
    if online:
        source.collect(store, subset)
    store = source.PublicFiles(cache, offline=True)
    raw = derive.table(store, partial=(subset == "changes"))
    check_scores(raw, subset, rows)
    print(f"Source check passed. {len(raw):,} pairs and 350 correction receipts.")
    with TemporaryDirectory() as temp:
        if target_dir:
            if online:
                target_dir.mkdir(parents=True, exist_ok=True)
            results = targets.inspect(store, source.PublicFiles(target_dir, offline=not online))
            path = Path(temp) / "targets.csv"
            derive.export(path, results)
            pinned(path)
            print("Reproduced 35 target evaluations.")
        if byte_check:
            check(online, "witness transfers require --online")
            path = Path(temp) / "witness.csv"
            derive.export(path, witness.inspect(source.PublicFiles(cache, offline=False)))
            pinned(path)
            print("Compared the members of seven episode pairs byte for byte.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, help="check the pinned release in this cache")
    parser.add_argument("--subset", choices=("sample", "changes", "all"), help="default with --inputs: all")
    parser.add_argument("--online", action="store_true", help="allow curl to fetch missing cache files")
    parser.add_argument("--targets", type=Path, help="verify the evaluation definitions in this second cache")
    parser.add_argument("--witness", action="store_true", help="fetch 14 episode ranges (193 MB, requires --online)")
    args = parser.parse_args()
    if not args.inputs and (args.online or args.subset or args.targets or args.witness):
        parser.error("source options require --inputs")
    if args.subset == "sample" and (args.targets or args.witness):
        parser.error("the sample does not include all target or witness tasks")
    if args.witness and not args.online:
        parser.error("--witness requires --online")
    try:
        rows = replay(ROOT / "data")
        if args.inputs:
            verify_inputs(rows, args.inputs, args.subset or "all", args.online,
                          args.targets, args.witness)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")


if __name__ == "__main__":
    main()
