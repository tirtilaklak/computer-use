"""Screen the pinned review sample for source evidence. Print aggregate counts only."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import verify
from verify import derive, source
from source import require

CONFIG = "https://huggingface.co/datasets/WebArena-Pro/WebArena-Pro/resolve/f3397d2a196aa34b4936772dc52a84fbec75d31a/"
SAMPLE = "977ee6d4d3defab6feb1543a9af67643f6776dbfa6ae84d7d433a65b64f6b767"
LOG = "episode/experiment.log"
GOAL = "episode/goal_object.pkl.gz"
STEP = re.compile(r" - INFO - step=(\d+) [^ ]+ action=(.*)")
CALL = re.compile(r"""send_msg_to_user\((?:text=|message=|msg=)?(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')\)""")
# Match only the exact byte envelope for a single text goal. Never load an object.
HEADER = b"}\x94(\x8c\x04type\x94\x8c\x04text\x94h\x02"
TAIL = b"\x94u\x85\x94."


def request_bytes(packed):
    require(len(packed) <= 16384, "compressed goal size")
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as f:
        data = f.read(65537)
    require(len(data) <= 65536, "goal size")
    if not (data.startswith(b"\x80\x04\x95") and data[3:11] == (len(data)-11).to_bytes(8, "little")
            and data[11:].startswith(HEADER) and data.endswith(TAIL)):
        return None
    field = data[11+len(HEADER):-len(TAIL)]
    n = {b"\x8c": 1, b"X": 4}.get(field[:1])
    if not n:
        return None
    size = int.from_bytes(field[1:1+n], "little")
    text = field[1+n:]
    if not text or len(text) != size or (size < 256) != (n == 1):
        return None
    text.decode("utf8", errors="strict")
    return text


def request_kind(text, intent):
    require(intent, "empty config")
    if text is None:
        return "unrecognized"
    if text == intent:
        return "equal"
    if text.startswith(intent) and text.count(intent) == 1:
        return "prefix"
    return "other"


def sample():
    raw = (HERE.parent / "sample.csv").read_bytes()
    require(source.digest(raw) == SAMPLE, "sample checksum")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf8"))))
    require(len(rows) == len({r["episode"] for r in rows}) == 236, "episode count")
    require(len({r["task"] for r in rows}) == 106, "task count")
    return rows


def terminal(log, steps):
    """A complete call must repeat and agree with the possibly abbreviated step record."""
    lines = log.decode("utf8").splitlines()
    seq = [(i, STEP.search(line)) for i, line in enumerate(lines) if " - INFO - step=" in line]
    require(seq and len(seq) == steps and all(m and int(m[1]) == n for n, (_, m) in enumerate(seq)),
            "incomplete log sequence")
    i, m = seq[-1]
    if "send_msg_to_user(" not in m[2]:
        return False, None
    if i < 4 or lines[i-4].strip() != "action:":
        return True, None
    call = lines[i-3].strip()
    if not CALL.fullmatch(call) or sum(line.strip() == call for line in lines) < 2:
        return True, None
    full = repr(call)
    if m[2] == full or (len(full) > 120 and m[2] == full[:117] + "..."):
        return True, call.encode("utf8")
    return True, None


def action_match(packed, call):
    """Look for a single matching length-delimited byte string. Never execute a call."""
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as f:
        data = f.read(16_000_001)
    require(len(data) <= 16_000_000, "action step too large")
    length = len(call)
    prefix = b"\x8c" + bytes([length]) if length < 256 else b"X" + length.to_bytes(4, "little")
    return data.count(prefix + call + b"\x94") == 1


def inputs():
    tasks = {}
    pins = source.strict_json((HERE / "configs.json").read_bytes())
    require(len(pins) == 21, "config count")
    for name, checksum in pins.items():
        require(re.fullmatch(r"configs/[a-z0-9-]+\.raw\.json", name), "config path")
        time.sleep(.35)
        body = subprocess.check_output([
            "curl", "-qfsSL", "--proto", "=https", "--proto-redir", "=https", "--max-time", "30",
            "--max-filesize", "3000000", "--retry", "2", CONFIG + name])
        require(source.digest(body) == checksum, "config mismatch")
        for row in source.strict_json(body):
            task = int(row["task_id"])
            require(task not in tasks and isinstance(row["intent"], str), "config record")
            tasks[task] = row["intent"].encode("utf8")
    require(len(tasks) == 300, "config panel")
    return tasks


def versions(rows, texts):
    """Count distinct request strings within each task, then remove only URL port numbers."""
    require(len(rows) == len(texts) and all(texts), "missing request")
    raw, masked = defaultdict(set), defaultdict(set)
    for row, text in zip(rows, texts):
        task = row["task"]
        raw[task].add(text)
        masked[task].add(re.sub(rb"(https?://[^/\s:]+:)\d+\b", rb"\1?", text))
    sizes = Counter(r["task"] for r in rows)
    return dict(repeated_tasks=sum(n > 1 for n in sizes.values()),
                distinct_within_task=sum(map(len, raw.values())),
                varying_tasks=sum(len(group) > 1 for group in raw.values()),
                varying_after_port_mask=sum(len(group) > 1 for group in masked.values()))


def screen(row, tasks, store, catalog, lengths, goals_only=False):
    root = "test/{model}/task-{task}/".format(**row)
    meta, line, members = catalog[root]
    fingerprint = derive.signature([(key, b-a+1-1536, sha) for key, (a, b, sha) in members.items()
                                   if key.startswith("episode/")])
    require(line == int(row["line"]) and fingerprint == row["episode"], "episode mismatch")
    n = meta["n_steps"]

    def read(*names):
        lo = members[names[0]][0]
        hi = members[names[-1]][1]
        block = store.get(meta["archive"], (lo, hi, lengths[meta["model"]]))
        return [source.unpack_member(block, lo, root+name, members[name]) for name in names]

    if goals_only:
        packed_goal, = read(GOAL)
        return request_bytes(packed_goal)
    log, packed_goal = read(LOG, GOAL)
    request = request_bytes(packed_goal)
    kind = request_kind(request, tasks[meta["task_id"]])
    png, = read(f"episode/screenshot_step_{n}.png")
    require(png.startswith(b"\x89PNG\r\n\x1a\n"), "missing PNG signature")
    sent, call = terminal(log, n)
    supported = False
    if call:
        step, = read(f"episode/step_{n-1}.pkl.gz")
        supported = action_match(step, call)
    return dict(text=request, kind=kind, terminal=sent, repeated=bool(call), matched=supported)


def aggregate(rows, records):
    require(len(rows) == len(records) == 236, "incomplete sample")
    totals = {}
    for label in ("all", "changed", "stable"):
        pairs = [(r, x) for r, x in zip(rows, records) if label == "all" or r["role"] == label]
        group = [x for r, x in pairs]
        kinds = Counter(x["kind"] for x in group)
        totals[label] = dict(episodes=len(group), tasks=len({r["task"] for r, _ in pairs}),
                             config_equal=kinds["equal"], config_prefix=kinds["prefix"],
                             config_other=kinds["other"], unrecognized=kinds["unrecognized"],
                             other_tasks=len({r["task"] for r, x in pairs if x["kind"] == "other"}),
                             terminal_log=sum(x["terminal"] for x in group),
                             repeated_call=sum(x["repeated"] for x in group),
                             step_match=sum(x["matched"] for x in group))
    pairs = Counter()
    for row, x in zip(rows, records):
        pairs[row["pair"]] += int(x["matched"])
    require(len(pairs) == 118, "pair count")
    totals["pairs_by_step_matches"] = [sum(k == n for k in pairs.values()) for n in (0, 1, 2)]
    totals["requests"] = versions(rows, [x["text"] for x in records])
    return totals


def online(rows, goals_only=False):
    verify.release()
    tasks = inputs()
    with tempfile.TemporaryDirectory() as temp:
        store = source.PublicFiles(Path(temp), False)
        catalog, lengths = source.catalog(store)
        require(set(tasks) == {meta["task_id"] for meta, _, _ in catalog.values()}, "task IDs")
        with ThreadPoolExecutor(max_workers=3) as pool:
            records = list(pool.map(lambda r: screen(r, tasks, store, catalog, lengths, goals_only), rows))
    return versions(rows, records) if goals_only else aggregate(rows, records)


def validate(totals, rows):
    for label in ("all", "changed", "stable"):
        group = totals[label]
        cohort = [r for r in rows if label == "all" or r["role"] == label]
        require(all(type(n) is int and n >= 0 for n in group.values()), "count type")
        require(group["episodes"] == len(cohort) and group["tasks"] == len({r["task"] for r in cohort}),
                "cohort size")
        require(sum(group[k] for k in ("config_equal", "config_prefix", "config_other", "unrecognized"))
                == len(cohort), "request totals")
        require(group["step_match"] <= group["repeated_call"] <= group["terminal_log"] <= len(cohort),
                "action totals")
        require(group["other_tasks"] <= min(group["tasks"], group["config_other"]), "task total")
    for name in totals["all"]:
        if name not in {"tasks", "other_tasks"}:
            require(totals["all"][name] == totals["changed"][name] + totals["stable"][name], "sum")
    stats = totals["requests"]
    require(stats["repeated_tasks"] == sum(n > 1 for n in Counter(r["task"] for r in rows).values())
            and 0 <= stats["varying_after_port_mask"] <= stats["varying_tasks"] <= stats["repeated_tasks"]
            and totals["all"]["tasks"] + stats["varying_tasks"] <= stats["distinct_within_task"] <= len(rows),
            "request diversity")
    a, b, c = totals["pairs_by_step_matches"]
    require(min(a, b, c) >= 0 and a+b+c == 118 and b+2*c == totals["all"]["step_match"], "pair totals")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="recheck upstream records in memory")
    parser.add_argument("--goals-only", action="store_true", help="recheck only request diversity online")
    args = parser.parse_args()
    rows = sample()
    expected = source.strict_json((HERE / "counts.json").read_bytes())
    validate(expected, rows)
    print("Sample and aggregate consistency checked.")
    if args.goals_only:
        require(online(rows, True) == expected["requests"], "request diversity differs")
        print("Reproduced the request diversity counts.")
    elif args.online:
        require(online(rows) == expected, "source replay differs")
        print("Verified archive members and reproduced the counts for all 236 episodes.")
