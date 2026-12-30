"""Run the four existing review policies on AgentRewardBench test tasks."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from fractions import Fraction
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import io
import json
from math import isfinite
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("review", HERE.parent / "decision" / "check.py")
review = module_from_spec(spec)
spec.loader.exec_module(review)
require = review.require
REV = "b6d17e646009d6cb63d5dd7be78807b680693f61"
BASE = f"https://huggingface.co/datasets/McGill-NLP/agent-reward-bench/resolve/{REV}/"
CSVS = {
    "annotations": "155be0e6530d190c14a056f0195aaafa081c2a45a36e8f72b922c9fdc6838367",
    "splits": "42bfeef886c1d7b216d31a6c8e9f7af58a6c4bd4d236df9f230e24c558c2499d",
}
GROUPS = ("assistantbench", "visualwebarena", "webarena", "workarena_l1", "workarena_l2")
PLAN = "a0110bdfe5d665f1acd0b71a57082f003232c6c9d6d2795d26c80450d5810028"
PROFILES = "173d1cc61f074c9fd2c0de42b6c0fb092e1753c4ef2dd44dc2ddef8b686e3b35"
IDS = "feb8c4f70eb697207b9af8e47eb3d9e3d92a6e5b9e121ff6d58530469e534707"
JUDGMENTS = "aba9496be36d066e4f24231bd22abd0a441e0d209205347dffa1ef9721830c0c"


def get(path):
    """Read a small public file, following only URLs constructed from checked inputs."""
    for attempt in range(4):
        try:
            with urlopen(BASE + quote(path), timeout=35) as response:
                data = response.read(500_001)
            require(len(data) <= 500_000, "Unexpected file size")
            return data
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == 3:
                raise
            delay = 2**attempt
            if isinstance(exc, HTTPError):
                if exc.code == 429:
                    reset = re.search(r't=(\d+)', exc.headers.get("RateLimit", ""))
                    delay = int(reset[1]) + 2 if reset else 65
                elif exc.code < 500:
                    raise
            time.sleep(delay)


def read_csv(name):
    data = get("data/" + name + ".csv")
    require(sha256(data).hexdigest() == CSVS[name], "Changed source CSV")
    return csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))


def selected():
    split = {}
    for row in read_csv("splits"):
        key = row["task_id"]
        require(key not in split and row["benchmark"] in GROUPS, "Invalid split")
        require(row["split"] in ("test", "dev"), "Unknown split")
        split[key] = row["benchmark"], row["split"]
    ratings, names = defaultdict(list), {}
    for row in read_csv("annotations"):
        benchmark, task, agent = (row[k] for k in ("benchmark", "task_id", "model_name"))
        group, part = split[task.replace(".resized", "").replace(".improved", "")]
        if part != "test":
            continue
        require(group.split("_")[0] == benchmark, "Benchmark mismatch")
        key = (group, task, agent)
        require(names.setdefault(key, row["exp_name"]) == row["exp_name"], "Multiple experiments")
        grade = row["trajectory_success"]
        require(grade in {"Successful", "Unsuccessful", "Unsure"}, "Unexpected human rating")
        ratings[key].append(grade)
    counts = Counter(group for group, part in split.values() if part == "test")
    require(Counter(group for group, task in {(g, t.replace(".resized", "").replace(".improved", "")) for g, t, a in ratings}) == counts,
            "Unexpected test task")
    return ratings


def fetch(key):
    group, task, agent = key
    bench = group.split("_")[0]
    require(all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", x) for x in key), "Source key")
    path = f"judgments/{bench}/{agent}/functional/{task}.json"
    data = get(path)
    j = json.loads(data)
    require((j["judge"], j["agent"], j["benchmark"]) == ("functional", agent, bench), "Join")
    info = j["trajectory_info"]
    reward = info["summary_info"]["cum_reward"]
    require(type(reward) in (int, float) and isfinite(reward), "Invalid reward")
    require(isinstance(j["goal"], str) and j["goal"].strip(), "Empty goal")
    run = info["trajectory_dir"].rstrip("/").split("/")[-1]
    require(task in run and agent in run, "Trajectory mismatch")
    signature = path.encode() + b"\0" + sha256(data).digest()
    return run, reward > 0.5, sha256(j["goal"].encode()).digest(), signature


def aggregate(ratings, data):
    require(len(ratings) == len(data) == len({z[0] for z in data}) == 1106, "Distinct runs")
    stats = Counter()
    buckets = defaultdict(lambda: defaultdict(list))
    goals, agents = defaultdict(set), defaultdict(set)
    for key, (_, auto, goal, _) in zip(sorted(ratings), data):
        g, task, agent = key
        normalized = task.replace(".resized", "").replace(".improved", "")
        require(agent not in agents[g, normalized], "Multiple runs for one agent and split ID")
        agents[g, normalized].add(agent)
        goals[g, normalized].add(goal)
        grades = ratings[key]
        stats["rows"] += len(grades)
        stats["runs"] += 1
        stats["multiple_ratings"] += int(len(grades) > 1)
        stats["nonunanimous"] += int(len(set(grades)) > 1)
        if grades[0] == "Unsure":
            stats["unsure_primary"] += 1
            continue
        cell = 2 * int(not auto) + int(grades[0] != "Successful")
        buckets["test"][g, normalized].append(cell)
        buckets["literal"][g, task].append(cell)
        if len(set(grades)) == 1:
            buckets["consistent"][g, normalized].append(cell)
    stats["tasks"] = len(goals)
    stats["different_goals"] = sum(len(v) > 1 for v in goals.values())
    for key, cells in buckets["test"].items():
        if len(goals[key]) == 1:
            buckets["same_goal"][key] = cells
    profiles = {}
    for variant, tasks in buckets.items():
        profiles[variant] = {}
        for group in GROUPS:
            counts = Counter(tuple(cells.count(i) for i in range(4))
                             for (g, _), cells in tasks.items() if g == group)
            profiles[variant][group] = [list(p) + [n] for p, n in sorted(counts.items())]
    return {"counts": dict(stats), "profiles": profiles}


def reconstruct():
    ratings = selected()
    with ThreadPoolExecutor(max_workers=8) as pool:
        data = list(pool.map(fetch, sorted(ratings)))
    source = sha256(b"".join(z[3] for z in data)).hexdigest()
    print("Judgment digest:", source, flush=True)
    require(source == JUDGMENTS, "Changed functional judgments")
    return aggregate(ratings, data)


def totals(profiles):
    counts = Counter()
    for row in profiles:
        require(len(row) == 5 and all(type(n) is int and n >= 0 for n in row), "Invalid profile")
        a, b, c, d, n = row
        require(1 <= a+b+c+d <= 4 and n > 0, "Invalid run count")
        counts[a, b, c, d] += n
    runs = [sum(p[i]*n for p,n in counts.items()) for i in range(4)]
    single = sum(n for p, n in counts.items() if sum(p) == 1)
    eligible = {p:n for p,n in counts.items() if sum(p) >= 2}
    size = sum(eligible.values())
    pair = [0]*4
    changes = [0]*3
    for (a,b,c,d), n in eligible.items():
        pair[2*int(a+b < 2) + int(a+c < 2)] += n
        if a+b == 1:
            delta = review.expected((a,b,c,d), 0, 4, 0)[0] - review.expected((a,b,c,d), 0, 4, 1)[0]
            changes[0 if delta > 0 else 1 if delta == 0 else 2] += n
    table = {}
    for policy in review.POLICIES:
        table[policy] = {}
        for cap in (2, 4):
            values = [Fraction(0)]*4
            for p, n in eligible.items():
                first = {"uniform": None, "passes_first": 0, "failures_first": 1,
                         "by_task": int(p[0]+p[1] < 2)}[policy]
                expected = review.expected(p, 0, cap, first)
                require(expected == review.exhaustive(p, policy, cap), "Permutation check")
                for i, v in enumerate(expected):
                    values[i] += v*n
            require(sum(values[1:]) == size, "Tasks lost")
            if cap == 4:
                require(values[1:] == [pair[0]+pair[2], pair[1]+pair[3], 0], "Full verdicts")
            table[policy]["two" if cap == 2 else "full"] = dict(zip(review.COLUMNS, map(str, values)))
    saved = (Fraction(table["passes_first"]["full"]["checks"]) -
             Fraction(table["by_task"]["full"]["checks"]))
    return dict(runs=runs, singletons=single, eligible=size, pair=pair,
                switched_fewer_equal_more=changes, checks_saved=str(saved), policies=table)


def report(data):
    results = {}
    for variant, groups in data["profiles"].items():
        require(set(groups) == set(GROUPS), "Unexpected benchmarks")
        results[variant] = totals([p for rows in groups.values() for p in rows])
        if variant == "test":
            results["benchmarks"] = {k:totals(v) for k,v in groups.items()}
    require(sum(results["test"]["runs"]) + data["counts"].get("unsure_primary", 0) == 1106,
            "Test coverage")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="Check the pinned public sources")
    parser.add_argument("--write", action="store_true", help="Rebuild the derived results")
    args = parser.parse_args()
    for filename, expected in [("protocol.md", PLAN), ("identifiers.md", IDS), ("profiles.json", PROFILES)]:
        require(sha256((HERE / filename).read_bytes()).hexdigest() == expected, "Changed " + filename)
    data = json.loads((HERE / "profiles.json").read_text(encoding="utf-8"))
    if args.online:
        require(reconstruct() == data, "Source profile mismatch")
    results = report(data)
    path = HERE / "results.json"
    output = json.dumps(results, indent=2) + "\n"
    if args.write:
        path.write_text(output, encoding="utf-8")
    require(path.read_text(encoding="utf-8") == output, "Policy totals changed")
    print("Scope | eligible | both, machine only, human only, neither | checks saved")
    for name, row in [("test", results["test"]), *results["benchmarks"].items(),
                      *((k, results[k]) for k in ("same_goal", "literal", "consistent"))]:
        print(name, row["eligible"], row["pair"], row["checks_saved"])
    print("Verified exact totals and permutation checks.")


if __name__ == "__main__":
    main()
