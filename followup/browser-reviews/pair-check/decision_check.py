"""Recompute the time trade-off from the published Online-Mind2Web histograms."""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import json

here = Path(__file__).resolve().parent
rows = json.loads((here / "frequencies.json").read_text())["histograms"]
fallback = json.loads((here / "order.json").read_text())["fallback"]


def estimate(label):
    total = count = possible = 0
    pairs = F()
    for size, auto, human, shared, weight in rows["complete_" + label]:
        if not 0 <= shared <= min(auto, human) <= max(auto, human) <= size == 6:
            raise ValueError("Unexpected pool")
        if auto + human - shared > size or type(weight) is not int or weight < 1:
            raise ValueError("Infeasible intersection or weight")
        total += weight
        possible += (shared >= 2) * weight
        if auto >= 2:
            count += weight
            pairs += F(weight * comb(shared, 2), comb(auto, 2))
    if total != 271:
        raise ValueError("Expected 271 complete tasks")
    return count, possible, pairs


v, hits, veto = estimate("both")
o, hits_o, single = estimate("o4")
if any(a < 2 or n != comb(a, 2) or k not in (0, n) or type(w) is not int or w <= 0
       for a, n, k, w in fallback) or sum(r[-1] for r in fallback) != o - v:
    raise ValueError("Inconsistent fallback counts")
extra = sum(F(w * k, n) for _, n, k, w in fallback)
if (v, o, hits, hits_o, extra, veto, single) != (139, 155, 128, 134, 6, F(3491, 30), F(599, 5)):
    raise ValueError("Check complete-task histograms")
if any(k not in (0, n) for _, n, k, _ in fallback):
    raise ValueError("A fallback pair choice can affect success")
# Rank and veto agree on the 139 common tasks. All pairs on each other
# task have the same outcome. These six added successes are tie-independent.
rank = veto + extra
tallies = json.loads((here / "frequencies.json").read_text())["tallies"]
if (sum(k[-1] for k in tallies) != o or sum(k[-1] * int(k[0]) for k in tallies) != v
        or [sum(F(k[j]) * k[-1] for k in tallies) for j in (1, 2, 3)] != [single, rank, veto]):
    raise ValueError("Tie-weighted totals do not agree")
increase = rank / veto - 1
per_extra = increase * v / (o - v)
print("Expected human-pass pairs", veto, rank)
print("Equal yield per hour at extra total time", increase, f"({100*float(increase):.3f}%)")
print("Extra time per fallback / average veto time per served task", per_extra)
print("When veto takes 60 minutes, extra minutes at equality", float(60 * increase))
