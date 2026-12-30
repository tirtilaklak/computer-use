"""Offline paired curator-hour check. Python 3.11, standard library only."""
import argparse
import hashlib
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

VERSION = "Ozdem-Field-Check-1.0"
ORDERS = (("plain-A", "group-B"), ("group-B", "plain-A"),
          ("plain-B", "group-A"), ("group-A", "plain-B"))
REASONS = ("eligible", "not_independent", "prior_exposure", "protocol_deviation",
           "missing_session", "incomplete_review", "withdrawn")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(d, keys):
    require(type(d) is dict and set(d) == set(keys.split()), "Unexpected or missing fields")


def number(n, minimum=0):
    require(type(n) is int and n >= minimum, "Invalid integer or code")
    return n


def array(items):
    require(type(items) is list, "Expected a list")
    return items


def unique(items):
    codes = [number(i, 1) for i in array(items)]
    require(len(codes) == len(set(codes)), "Repeated code")
    return set(codes)


def no_repeated_keys(pairs):
    require(len(dict(pairs)) == len(pairs), "Repeated JSON field")
    return dict(pairs)


def assign(n, pairs, basis):
    people = []
    while len(people) < number(n, 1):
        for order in random.SystemRandom().sample(ORDERS, 4):
            if len(people) == n:
                break
            sessions = [dict(arm=arm, prep=0, review=0, other=0, examples=[]) for arm in order]
            people.append(dict(id=len(people)+1, status="pending", sessions=sessions))
    return dict(protocol=VERSION, basis=basis, A=list(range(1, 2*number(pairs, 1)+1, 2)),
                B=list(range(2, 2*pairs+1, 2)), people=people)


def assess(reviews, people):
    votes = array(reviews)
    require(len(votes) in (2, 3), "Need two reviewers and a third only on dispute")
    readers = []
    for vote in votes:
        require(len(array(vote)) == 4, "Expected reviewer and three decisions")
        readers.append(vote[0])
        for value in vote[1:]:
            require(number(value) in (0, 1), "Use binary decisions")
    require(unique(readers).isdisjoint(people), "A curator cannot judge")
    dispute = votes[0][1:] != votes[1][1:]
    require(len(votes) == 2 + int(dispute), "Wrong reviewer count for agreement status")
    return all(sum(column) >= 2 for column in zip(*(v[1:] for v in votes)))


def analyze(data):
    fields(data, "protocol basis A B people")
    require(data["protocol"] == VERSION and data["basis"] in ("paid", "budgeted"),
            "Wrong protocol or time basis")
    sets = {s:unique(data[s]) for s in "AB"}
    require(sets["A"] and not sets["A"] & sets["B"] and len(sets["A"]) == len(sets["B"]),
            "Need matched disjoint task sets")
    roster = array(data["people"])
    for person in roster:
        fields(person, "id status sessions")
    ids = unique([p["id"] for p in roster])
    require(ids, "Empty roster")
    excluded, orders, totals = Counter(), Counter(), Counter()
    effects, block, source_pool = [], set(), {}
    for index, person in enumerate(roster):
        require(person["id"] == index+1, "Preserve frozen roster order")
        sessions = array(person["sessions"])
        require(len(sessions) == 2, "Keep two assigned slots")
        for s in sessions:
            fields(s, "arm prep review other examples")
            require(type(s["arm"]) is str, "Invalid assignment")
        order = tuple(s["arm"] for s in sessions)
        if index % 4 == 0:
            block.clear()
        require(order in ORDERS and order not in block, "Invalid counterbalancing")
        block.add(order)
        status = person["status"]
        require(status in REASONS, "Resolve pending or invalid status")
        times, seen, scores, origin = [], set(), {}, {}
        for session in sessions:
            arm, group = session["arm"].split("-")
            duration = sum(number(session[k]) for k in ("prep", "review", "other"))
            times.append(duration)
            rows = array(session["examples"])
            if status != "eligible":
                require(not rows and duration == 0, "Clear times and examples from excluded pairs")
            scores[arm] = 0
            scores[arm + "_selected"] = len(rows)
            counted = set()
            for row in rows:
                fields(row, "task recording inventory votes")
                task, recording = number(row["task"], 1), number(row["recording"], 1)
                require(task in sets[group], "Task outside assignment")
                require(recording not in seen, "Repeated recording code within curator")
                seen.add(recording)
                inventory = number(row["inventory"], 1)
                require(source_pool.setdefault(inventory, group) == group, "Same inventory in both task sets")
                require(origin.setdefault(inventory, arm) == arm, "Inventory crosses task sets")
                if assess(row["votes"], ids) and inventory not in counted:
                    scores[arm] += 1
                    counted.add(inventory)
        if status != "eligible":
            excluded[status] += 1
        elif times != [3600, 3600]:
            excluded["wrong_duration"] += 1
        else:
            orders[order] += 1
            totals.update(scores)
            effects.append(scores["group"] - scores["plain"])
    n = len(effects)
    report = dict(protocol=VERSION, basis=data["basis"], assigned=len(roster),
                  exclusions=dict(excluded), complete_pairs=n, curator_hours_per_method=n)
    if n < 5 or len(orders) != 4:
        report["withheld"] = "Need at least five independent complete pairs and all four orders"
        return report
    report.update(plain_per_hour=totals["plain"]/n, grouped_per_hour=totals["group"]/n,
                  paired_mean_change=statistics.mean(effects),
                  paired_median_change=statistics.median(effects),
                  paired_sample_sd=statistics.stdev(effects),
                  order_imbalance=max(orders.values())-min(orders.values()))
    for arm, label in (("plain","plain"), ("group","grouped")):
        selected = totals[arm + "_selected"]
        rejected = selected - totals[arm]
        report[label + "_selected"] = selected
        report[label + "_rejected"] = rejected
        report[label + "_rejected_fraction"] = rejected / selected if selected else None
    return report


def grouping(root, paths):
    """Group aliases by exact file inventory within one task."""
    groups = {}
    require(array(paths), "Empty path list")
    for alias, raw in enumerate(paths, 1):
        require(type(raw) is str and raw and not Path(raw).is_absolute(), "Relative paths only")
        folder = root
        for part in Path(raw).parts:
            folder = folder / part
            require(part != ".." and not folder.is_symlink(), "Unsafe path")
        require(folder != root and folder.is_dir(), "Missing recording directory")
        inventory = []
        for file in sorted(folder.rglob("*")):
            require(not file.is_symlink(), "Symlink in recording")
            if file.is_dir():
                continue
            require(file.is_file(), "Unsupported recording entry")
            with file.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").digest()
            inventory.append((file.relative_to(folder).as_posix(), file.stat().st_size, digest))
        require(inventory, "Empty recording")
        groups.setdefault(tuple(inventory), []).append(alias)
    return list(groups.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("assign")
    start.add_argument("people", type=int)
    start.add_argument("pairs", type=int)
    start.add_argument("basis", choices=["paid", "budgeted"])
    commands.add_parser("group").add_argument("root", type=Path)
    commands.add_parser("analyze")
    args = parser.parse_args()
    try:
        if args.command == "assign":
            result = assign(args.people, args.pairs, args.basis)
        else:
            value = json.load(sys.stdin, object_pairs_hook=no_repeated_keys)
            result = grouping(args.root.resolve(), value) if args.command == "group" else analyze(value)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, RecursionError, ValueError, OverflowError) as err:
        sys.exit(str(err) if type(err) is ValueError else "Invalid input or unreadable recording")
