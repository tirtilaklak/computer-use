"""Aggregate-only comparison of two-recording decisions on the published panel."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import verify

PRO = "gemini-3.1-pro-preview"
OMNI = PRO + "-omni"
VARIANTS = frozenset([PRO, OMNI])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def selective(passing, same, variants=VARIANTS):
    """Precondition: only the two designated labels can share an inventory."""
    if len(passing) != 2 or passing != variants:
        return len(passing) >= 2
    return not same()


def panel():
    path = ROOT / "data" / "observations.csv"
    verify.pinned(path)
    tasks = defaultdict(dict)
    with path.open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            labels = tasks[int(row["task"])]
            require(row["model"] not in labels, "duplicate observation")
            labels[row["model"]] = row
    require(len(tasks) == 300, "task count")
    return tasks


def audit(tasks):
    counts = Counter()
    confusion = {name: Counter(dict(tp=0, fp=0, tn=0, fn=0))
                 for name in ("labels", "merge_variants", "selective_inventory", "selective_hashes")}
    for rows in tasks.values():
        require(len(rows) == 9 and VARIANTS <= rows.keys(), "unexpected labels")
        for a, b in combinations(rows, 2):
            same = rows[a]["episode"] == rows[b]["episode"]
            require(not same or {a, b} == VARIANTS, "unexpected sharing, use full inventory")
            require(same == (rows[a]["pair"] == rows[b]["pair"]), "hash partition mismatch")
            counts["within_task_pairs"] += 1
            counts["shared_pairs"] += same

        passing = {name for name, row in rows.items() if row["selected_band"] == "full"}
        n = len(passing)
        expected = len({rows[m]["episode"] for m in passing}) >= 2
        counts["tasks"] += 1
        counts["full_credit_labels"] += n
        counts["eligible"] += expected
        counts["fewer_than_two"] += n < 2
        counts["exactly_two"] += n == 2
        counts["three_or_more"] += n > 2
        counts["passing_pairs"] += n * (n - 1) // 2
        counts["both_variants_pass"] += VARIANTS <= passing

        def compare(field):
            counts[field + "_checks"] += 1
            return rows[PRO][field] == rows[OMNI][field]

        predictions = {
            "labels": n >= 2,
            "merge_variants": n - int(VARIANTS <= passing) >= 2,
            "selective_inventory": selective(passing, lambda: compare("episode")),
            "selective_hashes": selective(passing, lambda: compare("pair")),
        }
        for name, predicted in predictions.items():
            key = ("t" if predicted == expected else "f") + ("p" if predicted else "n")
            confusion[name][key] += 1
    return dict(counts=counts, decisions=confusion)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="recheck public indexes and file inventories")
    args = parser.parse_args()
    tasks = panel()
    expected = json.loads((HERE / "results.json").read_bytes())
    result = audit(tasks)
    require(result == expected["original"], "original panel changed")
    print("Original panel verified.", json.dumps(result, sort_keys=True))
    if args.online:
        sys.path.insert(0, str(HERE))
        import sources
        sources.verify_sources(tasks, expected)
        print("Verified the source metadata and inventory results for all five releases.")


if __name__ == "__main__":
    main()
