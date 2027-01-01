"""An audit of browser demonstrations using archived reviewer decisions."""

from collections import Counter
from fractions import Fraction as Q
import json
from math import comb, sqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from archive import groups, manifest, need, tables

MODES = ("outcome", "binary", "score")


def count(panel, mode):
    return sum(v[0] and v[mode] for v in panel.values())


def histogram(runs, mode):
    h = Counter((len(p), count(p, mode)) for _, _, _, p in runs)
    return [[n, k, c] for (n, k), c in sorted(h.items())]


def validate(h):
    seen = set()
    for n, k, c in h:
        need(
            all(type(x) is int for x in (n, k, c))
            and n in (2, 3)
            and 0 <= k <= n
            and c > 0
            and (n, k) not in seen,
            "Invalid panel frequencies",
        )
        seen.add((n, k))


def approvals(h):
    validate(h)
    return sum(c for n, k, c in h if n == k)


def review(h):
    validate(h)
    first = sum(Q(k * c, n) for n, k, c in h)
    both = sum(Q(k * (k - 1) * c, n * (n - 1)) for n, k, c in h)
    N = sum(c for n, k, c in h)
    return dict(
        tasks=N,
        one_mean=str(first),
        two_mean=str(both),
        mean_withdrawn=str(first - both),
        one_range=[approvals(h), sum(c for n, k, c in h if k >= 1)],
        two_range=[approvals(h), sum(c for n, k, c in h if k >= 2)],
        all_pass=approvals(h),
        extra_checks_if_first_passes=str(first),
        mean_work_if_first_passes=str(N + first),
    )


def chance(n, k, m):
    """Hypergeometric probability mass for m distinct tasks out of n, k favorable."""
    need(0 <= k <= n and 0 <= m <= n, "Invalid sampling counts")
    return {
        i: Q(comb(k, i) * comb(n - k, m - i), comb(n, m))
        for i in range(max(0, m - n + k), min(k, m) + 1)
    }


def baseline(high, low, match):
    validate(high)
    validate(low)
    target = approvals(high)
    distribution = {0: Q(1)}
    for sizes in ((2, 3),) if not match else ((2,), (3,)):
        drawn = sum(c for n, k, c in high if n in sizes)
        population = [r for r in high + low if r[0] in sizes]
        total = sum(c for n, k, c in population)
        wins = sum(c for n, k, c in population if k == n)
        updated = Counter()
        for i, p in chance(total, wins, drawn).items():
            for j, t in distribution.items():
                updated[i + j] += t * p
        distribution = updated
    need(sum(distribution.values()) == 1, "Probability mass mismatch")
    expected = sum(k * p for k, p in distribution.items())
    tail = sum(p for k, p in distribution.items() if k >= target)
    return dict(
        expected=str(expected),
        at_least_target=str(tail),
        mean=round(float(expected), 6),
        tail=round(float(tail), 8),
    )


def wilson(successes, n):
    # An explicitly hypothetical independent-task reference interval only.
    p = successes / n
    z = 1.959963984540054
    centre, spread = p + z * z / (2 * n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((centre + s * spread) / (1 + z * z / n), 5) for s in (-1, 1)]


def columns(runs):
    return {name: histogram(runs, i) for i, name in enumerate(MODES)}


def summary(freq):
    expected = {}
    for tag, tab in freq.items():
        need(set(tab) == set(MODES), "Unexpected outcome or process condition")
        rosters = {tuple(sum(c for n, _, c in h if n == s) for s in (2, 3)) for h in tab.values()}
        need(len(rosters) == 1, "Panel sizes differ")
        for m in ("binary", "score"):
            need(
                approvals(tab[m]) <= approvals(tab["outcome"]),
                "Joint approval requires a successful outcome",
            )
        expected[tag] = {nm: review(h) for nm, h in tab.items()}
    for tag in ("uv_pass", "uv_reject_high", "uv_reject_low"):
        n = expected[tag]["binary"]["tasks"]
        need(n > 0, "Empty reference stratum")
        for mode in MODES:
            v = expected[tag][mode]
            v["reference_wilson_95"] = wilson(v["all_pass"], n)
    for mode in ("binary", "score"):
        high, low = [freq["uv_reject_" + t][mode] for t in ("high", "low")]
        expected["sampling_" + mode] = dict(
            runs_only=baseline(high, low, False), match_reviews=baseline(high, low, True)
        )
    return expected


def profile(runs):
    accepts = [r for r in runs if r[1]]
    recover = [r for r in runs if not r[1] and r[2] >= 0.8]
    other = [r for r in runs if not r[1] and r[2] < 0.8]

    def num(rs, i):
        return approvals(histogram(rs, i))

    out = {}
    for tag, rows in [("pass", accepts), ("high", recover), ("low", other)]:
        out[tag + "_runs"] = len(rows)
        for i, name in enumerate(MODES):
            out[tag + "_" + name] = num(rows, i)
    out["pass_outcome_minus_binary"] = out["pass_outcome"] - out["pass_binary"]
    return out


def leave_out(runs):
    sites = set(r[0] for r in runs)
    readers = set(v for *_, p in runs for v in p)
    web = [profile([r for r in runs if r[0] != site]) for site in sites]
    # Drop every task involving the omitted reviewer, never truncate a panel.
    panels = [profile([r for r in runs if who not in r[3]]) for who in readers]

    def ranges(rows):
        return {k: [min(x[k] for x in rows), max(x[k] for x in rows)] for k in rows[0]}

    return dict(
        site_count=len(sites),
        reviewer_codes=len(readers),
        without_one_site=ranges(web),
        without_one_reviewer=ranges(panels),
        exactly_two_readers=profile([r for r in runs if len(r[3]) == 2]),
    )


def later(rejected):
    rows = [list(p.values()) for *_, p in rejected if count(p, 1) == len(p)]
    by_vote = Counter(v[3] or "missing" for panel in rows for v in panel)
    by_run = Counter()
    for panel in rows:
        options = {v[3] for v in panel}
        by_run[
            "incomplete" if "" in options else "split" if len(options) > 1 else next(iter(options))
        ] += 1
    return dict(panels=dict(by_run), records=dict(by_vote))


def interrater(runs):
    a = [list(p.values()) for *_, p in runs if len(p) == 2]
    out = {"exactly_two": len(a)}
    for i, mode in enumerate(MODES):
        out[mode] = dict(
            agree=sum(x[i] == y[i] for x, y in a),
            disagree_all_sizes=sum(len(set(v[i] for v in p.values())) > 1 for *_, p in runs),
        )
    return out


def compute(runs):
    machine = [r for r in runs if r[1]]
    high = [r for r in runs if not r[1] and r[2] >= 0.8]
    low = [r for r in runs if not r[1] and r[2] < 0.8]
    groups_ = dict(
        uv_pass=machine,
        uv_reject_high=high,
        uv_reject_low=low,
        uv_pass_high=[r for r in machine if r[2] >= 0.8],
        uv_pass_perfect=[r for r in machine if r[2] == 1],
    )
    freq = {k: columns(v) for k, v in groups_.items()}
    return dict(
        frequencies=freq,
        policy=summary(freq),
        after_rejection=dict(high=later(high), low=later(low)),
        high_reviews=sum(len(p) for *_, p in high),
        counts=dict(
            runs=len(runs),
            annotations=sum(len(p) for *_, p in runs),
            informed_absent=sum(v[3] == "" for *_, p in runs for v in p.values()),
        ),
        sensitivity=leave_out(runs),
        agreements=interrater(runs),
    )


def main():
    need(sys.argv[1:] in ([], ["--online"]), "Use no flag or --online")
    path = HERE / "results.json"
    expected = json.loads(path.read_text())
    manifest()
    need(summary(expected["frequencies"]) == expected["policy"], "Policy check failed")
    if "--online" in sys.argv:
        m, h = tables()
        row = compute(groups(m.to_pylist(), h.to_pylist()))
        need(row == expected, "Source counts differ")
        print("Pinned data reproduced all tables, including robustness checks.")
    else:
        print("Policy arithmetic reproduced from the grouped frequencies.")


if __name__ == "__main__":
    main()
