"""A fixed order can yield very different pairs. No learning or future guarantee."""

from collections import Counter
from fractions import Fraction as F
from itertools import combinations, permutations
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pairs import ALL, complete
from archive_pairs import aligned, load, need


def order_control(tasks):
    candidates = [(set(i for i in ALL if t[i][1]), set(i for i in ALL if t[i][0])) for t in tasks]
    available = [(a, h) for a, h in candidates if len(a) >= 2]
    distribution = Counter()
    for perm in permutations(ALL):
        selected = [[i for i in perm if i in a][:2] for a, _ in available]
        hits = sum(set(chosen) <= h for chosen, (_, h) in zip(selected, available))
        distribution[hits] += 1
    overlap = Counter()
    for t in tasks:
        q = [i for i in ALL if t[i][1]]
        if len(q) >= 2 and sum(t[i][2] for i in q) < 2:
            pairs = list(combinations(q, 2))
            n = sum(all(t[k][0] for k in p) for p in pairs)
            overlap[len(q), len(pairs), n] += 1
    return dict(
        orders=[[k, v] for k, v in sorted(distribution.items())],
        fallback=[[a, n, k, c] for (a, n, k), c in sorted(overlap.items())],
    )


def verify(control, summary):
    order_counts = control["orders"]
    need(
        sum(n for k, n in order_counts) == 720
        and all(0 <= k <= 155 and n >= 1 for k, n in order_counts),
        "Invalid order count",
    )
    need(
        F(sum(k * n for k, n in order_counts), 720)
        == F(summary["policies"]["complete_o4"]["mean_surviving_tasks"]),
        "Order average differs",
    )
    fallback = control["fallback"]
    need(
        sum(c for a, n, k, c in fallback) == 16
        and sum(F(k * c, n) for a, n, k, c in fallback) == 6,
        "Missing fallback tasks",
    )


if __name__ == "__main__":
    need(sys.argv[1:] in ([], ["--online"]), "Use no flag or --online")
    control = json.loads((HERE / "order.json").read_text())
    verify(control, json.loads((HERE / "summary.json").read_text()))
    if "--online" in sys.argv:
        need(order_control(complete(aligned(load()))) == control, "Source order discrepancy")
    print("Order control passed.")
