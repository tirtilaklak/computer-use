"""Compare choices among two or more successful agent entries for one task."""

from collections import Counter
from fractions import Fraction as F
from itertools import combinations
import json
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from archive_pairs import NAMES, aligned, load, need, sources

ALL = tuple(range(6))
JUDGES = {"o4": (1,), "gpt4o": (2,), "both": (1, 2)}


def complete(tasks):
    return [t for t in tasks if all(None not in cell for cell in t)]


def eligible(t, judge, agents=ALL, common=True):
    fields = (0, 1, 2) if common else (0,) + JUDGES[judge]
    return [i for i in agents if all(t[i][s] is not None for s in fields)]


def pair_histogram(tasks, judge, agents=ALL, common=True):
    hist = Counter()
    for t in tasks:
        pool = eligible(t, judge, agents, common)
        passes = {i for i in pool if all(t[i][j] for j in JUDGES[judge])}
        human = {i for i in pool if t[i][0]}
        hist[len(pool), len(passes), len(human), len(passes & human)] += 1
    return [[*key, n] for key, n in sorted(hist.items())]


def qpair(p):
    return dict(exact=str(p), percent=round(100 * float(p), 4))


def calc(hist):
    counts = ("both_qualify some_pair every_pair none_survive some_not_all "
              "total_pairs good_pairs disjoint_slots min_disjoint max_disjoint")
    rows, seen = Counter(dict.fromkeys(counts.split(), 0)), set()
    one = F(0)
    for size, a, h, k, n in hist:
        need(
            all(type(v) is int for v in (size, a, h, k, n))
            and n >= 1
            and 0 <= k <= min(a, h)
            and a + h - k <= size <= 6
            and (size, a, h, k) not in seen,
            "Invalid aggregate histogram",
        )
        seen.add((size, a, h, k))
        rows["tasks"] += n
        rows["agent_cells"] += size * n
        rows["machine_yes"] += (a >= 2) * n
        rows["human_yes"] += (h >= 2) * n
        rows["newly_qualified"] += (a < 2 <= h) * n
        rows["lost_qualification"] += (h < 2 <= a) * n
        if a < 2:
            continue
        rows["both_qualify"] += (h >= 2) * n
        rows["some_pair"] += (k >= 2) * n
        rows["every_pair"] += (k == a) * n
        rows["none_survive"] += (k < 2) * n
        rows["some_not_all"] += (2 <= k < a) * n
        rows["total_pairs"] += comb(a, 2) * n
        rows["good_pairs"] += comb(k, 2) * n
        # Pair each good candidate to a bad one first for the minimum.
        rows["disjoint_slots"] += (a // 2) * n
        rows["min_disjoint"] += max(0, a // 2 - (a - k)) * n
        rows["max_disjoint"] += (k // 2) * n
        one += F(n * comb(k, 2), comb(a, 2))
    need(rows["tasks"], "No input tasks")
    if not rows["machine_yes"]:
        return dict(rows, mean_surviving_tasks="0", equal_tasks=None,
                    all_tasks=qpair(F(0)), equal_pairs=None)
    return dict(
        rows,
        mean_surviving_tasks=str(one),
        equal_tasks=qpair(one / rows["machine_yes"]),
        all_tasks=qpair(one / rows["tasks"]),
        equal_pairs=qpair(F(rows["good_pairs"], rows["total_pairs"])),
    )


def score(task, pair):
    return all(task[i][0] for i in pair)


def choose(task, pairs, value):
    high = max(value(p) for p in pairs)
    choices = [p for p in pairs if value(p) == high]
    return F(sum(score(task, p) for p in choices), len(choices))


def training(tasks):
    rates = []
    for j in ALL:
        rows = [t[j][0] for t in tasks if t[j][1]]
        rates.append(F(sum(rows), len(rows)) if rows else F(-1))
    return rates


def decisions(tasks):
    banks = [training(tasks[1::2]), training(tasks[::2])]
    tallies = Counter()
    for j, t in enumerate(tasks):
        pair_list = list(combinations([i for i in ALL if t[i][1]], 2))
        if not pair_list:
            continue
        narrow = [p for p in pair_list if all(t[i][2] for i in p)]
        uniform = choose(t, pair_list, lambda pair: 0)
        pick = choose(t, pair_list, lambda pair: sum(t[i][2] for i in pair))
        prior = choose(t, pair_list, lambda pair: sum(banks[j % 2][i] for i in pair))
        hard = choose(t, narrow, lambda p: 0) if narrow else F(0)
        row = (
            int(bool(narrow)),
            uniform,
            pick,
            hard,
            prior,
            int(score(t, pair_list[0])),
            int(score(t, pair_list[-1])),
        )
        tallies[row] += 1
    return [[str(x) for x in k] + [n] for k, n in sorted(tallies.items())]


def compare(tallies):
    out = {}
    for tag, g in [("all", None), ("consensus", 1), ("fallback", 0)]:
        subset = [
            (tuple(F(s) for s in row[1:-1]), row[-1])
            for row in tallies
            if g is None or int(row[0]) == g
        ]
        need(
            all(
                type(n) is int and n > 0 and len(steps) == 6 and all(0 <= x <= 1 for x in steps)
                for steps, n in subset
            ),
            "Invalid choices",
        )
        size = sum(n for _, n in subset)
        if not size:
            out[tag] = {"tasks": 0, "rate": None}
            continue
        wins = {"tasks": size}
        for i, mode in enumerate(("uniform", "tie_break", "veto", "other_fold", "first", "last")):
            avg = sum(steps[i] * n for steps, n in subset) / size
            wins[mode] = dict(
                qpair(avg),
                tasks=round(float(avg) * size, 4),
                improved_vs_uniform=sum(n for x, n in subset if x[i] > x[0]),
                worse_vs_uniform=sum(n for x, n in subset if x[i] < x[0]),
            )
        out[tag] = wins
    return out


def agreement(tasks):
    out = {}
    for i, agent in enumerate(NAMES):
        raw = [t[i] for t in tasks]
        simple = {
            "available_human_passes": sum(z[0] == 1 for z in raw),
            "could_not_execute": sum(z[0] is None for z in raw),
        }
        for code in ("o4", "gpt4o"):
            j = JUDGES[code][0]
            valid = [z for z in raw if z[0] is not None and z[j] is not None]
            simple[code] = dict(
                machine_missing=sum(z[j] is None for z in raw),
                matched=len(valid),
                machine_passes=sum(z[j] for z in valid),
                agreement=sum(z[0] == z[j] for z in valid),
            )
        out[agent] = simple
    return out


def compute(tasks):
    clean = complete(tasks)
    h = {}
    for judge in JUDGES:
        h["complete_" + judge] = pair_histogram(clean, judge)
        h["all_common_" + judge] = pair_histogram(tasks, judge)
        h["all_available_" + judge] = pair_histogram(tasks, judge, common=False)
        for i in ALL:
            h["omit_" + NAMES[i] + "_" + judge] = pair_histogram(
                clean, judge, [k for k in ALL if k != i]
            )
    choices = decisions(clean)
    return dict(
        histograms=h,
        policies={k: calc(v) for k, v in h.items()},
        comparisons=compare(choices),
        tallies=choices,
        agreement=agreement(tasks),
    )


def main():
    need(sys.argv[1:] in ([], ["--online"]), "Use no flag or --online")
    sources()
    result = json.loads((HERE / "summary.json").read_text())
    data = json.loads((HERE / "frequencies.json").read_text())
    need(
        {k: calc(v) for k, v in data["histograms"].items()} == result["policies"],
        "Pair arithmetic mismatch",
    )
    need(compare(data["tallies"]) == result["comparisons"], "Rule comparison mismatch")
    if "--online" in sys.argv:
        need(compute(aligned(load())) == {**result, **data}, "Source replay differs")
        print("Recomputed all 13 source files.")
    else:
        print("Grouped pair and choice arithmetic checks passed.")


if __name__ == "__main__":
    main()
