"""Evaluate review order exactly. No simulation or third-party packages."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import permutations
import json
from math import factorial
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
SOURCE = ("https://huggingface.co/datasets/webarenapro/agent_trajectory_reviews/"
          "resolve/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671/traces_reviews.json")
REVIEW_SHA = "e9a2a11cb0d48dd60c01d09eccf52c5bbcac5f44a9790e168296d50f0af31fa1"
PROFILE_SHA = "4773d9520979ffb0b5ddccd24e9178fe6fc77eedee0b8d33ddc8ea17eb1b2603"
CELLS = ("both", "computed_only", "human_only", "neither")
POLICIES = ("uniform", "passes_first", "failures_first", "by_task")
# Each result counts checks, tasks with a pair, tasks without a pair, unresolved tasks.
COLUMNS = ("checks", "pair", "impossible", "unresolved")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_profiles():
    raw = (HERE.parent / "validation" / "results.json").read_bytes()
    require(sha256(raw).hexdigest() == PROFILE_SHA, "Validation file changed")
    rows = json.loads(raw)["profiles"]
    profiles = {tuple(r[c] for c in CELLS): r["tasks"] for r in rows}
    require(len(profiles) == len(rows) == 27 and sum(profiles.values()) == 169, "Task profiles")
    require(sum(sum(p)*n for p, n in profiles.items()) == 296, "Distinct runs")
    require(sum(n for p, n in profiles.items() if sum(p[:2]) >= 2) == 40, "Two automated passes")
    require(sum(n for p, n in profiles.items() if sum(p) >= 2 and sum(p[:2]) == 1) == 17,
            "Tasks where the ordering changes")
    require(sum(n for (a, b, c, d), n in profiles.items() if a+b < 2 and a+c >= 2) == 2,
            "Human pair missed by filtering")
    return profiles


def verify_source(profiles):
    with urlopen(SOURCE, timeout=45) as response:
        raw = response.read(2_000_001)
    require(sha256(raw).hexdigest() == REVIEW_SHA, "Review digest mismatch")
    records = json.loads(raw)["records"]
    runs = {}
    for row in records:
        grades = row["computed_outcome"], row["human_outcome"]
        require(set(grades) <= {"solved", "unsolved"}, "Unexpected grade")
        item = row["task_id"], 2*(grades[0] == "unsolved") + (grades[1] == "unsolved")
        require(runs.setdefault(row["run_id"], item) == item, "Conflicting duplicate")
    require((len(records), len(runs)) == (300, 296), "Archive coverage")
    tasks = defaultdict(lambda: [0]*4)
    for task, cell in runs.values():
        tasks[task][cell] += 1
    require(Counter(map(tuple, tasks.values())) == profiles, "Source profiles")


@lru_cache(None)
def expected(remaining, yes, budget, first):
    """Draw without replacement, counting each inspected ID once."""
    if yes >= 2:
        return (0, 1, 0, 0)
    if yes + sum(remaining) < 2:
        return (0, 0, 1, 0)
    if budget == 0:
        return (0, 0, 0, 1)
    options = [i for i, n in enumerate(remaining) if n]
    preferred = [i for i in options if i // 2 == first]
    pool = preferred or options
    total = sum(remaining[i] for i in pool)
    result = [1, 0, 0, 0]
    for i in pool:
        updated = list(remaining)
        updated[i] -= 1
        branch = expected(tuple(updated), yes + (i % 2 == 0), budget-1, first)
        for j, x in enumerate(branch):
            result[j] += Fraction(remaining[i], total) * x
    return tuple(result)


def exhaustive(profile, policy, cap):
    """Independent check by positions of the second pass and the (n-1)th failure.

    An n-run task becomes impossible after n-1 human failures. Permuting the
    IDs, then stably sorting by machine label, gives uniform within-label ties.
    """
    a, b, c, d = profile
    labels = [(True, True)]*a + [(True, False)]*b + [(False, True)]*c + [(False, False)]*d
    n = len(labels)
    if n < 2:
        return (0, 0, 1, 0)
    counts = [0]*4
    for order in permutations(labels):
        if policy != "uniform":
            descending = policy == "passes_first" or (policy == "by_task" and a+b >= 2)
            order = sorted(order, key=lambda run: run[0], reverse=descending)
        positive = [j for j, (_, hit) in enumerate(order, 1) if hit]
        negative = [j for j, (_, hit) in enumerate(order, 1) if not hit]
        pair = len(positive) >= 2
        stop = positive[1] if pair else negative[n-2]
        counts[0] += min(cap, stop)
        counts[3 if stop > cap else 1 if pair else 2] += 1
    return tuple(Fraction(x, factorial(n)) for x in counts)


def compute(profiles):
    results = []
    for policy in POLICIES:
        for cap in range(1, max(map(sum, profiles))+1):
            totals = [0]*4
            for profile, n in profiles.items():
                if sum(profile) < 2:
                    continue
                first = {"uniform": None, "passes_first": 0, "failures_first": 1,
                         "by_task": int(sum(profile[:2]) < 2)}[policy]
                values = expected(profile, 0, cap, first)
                require(values == exhaustive(profile, policy, cap), (profile, policy, cap))
                for i, x in enumerate(values):
                    totals[i] += x*n
            require(sum(totals[1:]) == 76, "Assessable tasks")
            if cap == 6:
                require(totals[1:] == [37, 39, 0], "Full decision")
            results.append(dict(policy=policy, cap=cap, **dict(zip(COLUMNS, map(str, totals)))))
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--online", action="store_true", help="Verify all profiles against the May archive")
    cli.add_argument("--write", action="store_true", help="Rebuild the aggregate table")
    args = cli.parse_args()
    profiles = read_profiles()
    if args.online:
        verify_source(profiles)
    table = compute(profiles)
    path = HERE / "results.json"
    result = json.dumps(table, indent=2) + "\n"
    if args.write:
        path.write_text(result, encoding="utf-8")
    require(path.read_text(encoding="utf-8") == result, "Changed policy totals")
    print("Verified 296 runs, 169 tasks, 76 with at least two runs.")
    if args.online:
        print("All profiles matched the pinned May archive.")
    print("policy cap", *COLUMNS)
    for row in table:
        print(*row.values())


if __name__ == "__main__":
    main()
