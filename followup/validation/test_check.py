"""Run offline tests or add --online for a separate SQLite count from the source."""
from dataclasses import replace
from fractions import Fraction
from itertools import product
import json
from math import comb
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check

ONLINE = "--online" in sys.argv
if ONLINE:
    sys.argv.remove("--online")


def run(i, a=True, b=True, reviewer="r1", task="t1"):
    return check.Run(task, str(i), "name" + str(i), "m", a, b, frozenset([reviewer]))


class Validation(unittest.TestCase):
    def test_original_stop_and_amendment(self):
        pair = [run(1), run(1, reviewer="r2")]
        with self.assertRaisesRegex(ValueError, "original stop"):
            check.collapse(pair)
        merged = check.collapse(pair, amended=True)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].reviewers, {"r1", "r2"})
        self.assertEqual(check.pair_summary(check.tasks(pair))["repeated"], 1)
        self.assertEqual(check.pair_summary(check.tasks(merged))["tasks"], 0)

    def test_unresolvable_conflicts(self):
        for other in (run(1), run(1, False, True, "r2"), run(1, True, False, "r2"),
                      run(1, reviewer="r2", task="t2"), replace(run(2), name="name1")):
            with self.assertRaises(ValueError):
                check.collapse([run(1), other], amended=True)

    def test_unexpected_labels_and_flag(self):
        with self.assertRaisesRegex(ValueError, "unexpected outcome"):
            check.parse(dict(computed_outcome="solved", human_outcome="unknown"))
        with self.assertRaisesRegex(ValueError, "agreement flag"):
            check.parse(dict(computed_outcome="solved", human_outcome="solved",
                             outcome_validation="disagree"))
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            check.checked(b"changed", check.REVIEW_HASH)

    def test_task_eligibility_does_not_guarantee_a_shared_pair(self):
        data = check.tasks([run(1), run(2, True, False), run(3, False, True)])
        self.assertEqual(check.decision(data, 2)["both"], 1)
        self.assertEqual(check.pair_summary(data)["both_pass"], 0)

    def test_weighting(self):
        data = check.tasks([run(1), run(2), run(3, task="t2"), run(4, task="t2"),
                            run(5, True, False, task="t2")])
        summary = check.pair_summary(data)
        self.assertEqual((summary["both_pass"], summary["pairs"]), (2, 4))
        self.assertEqual(summary["task_then_pair"], "2/3")

    def test_two_reviewers_and_two_runs(self):
        rows = [run(1), run(2), run(2, reviewer="r2")]
        result = check.diagnostics(rows, check.collapse(rows, amended=True))
        self.assertEqual(result["different_reviewers"]["both"], 1)
        self.assertEqual(result["units"]["computed"]["changed_by_models"], 1)
        self.assertEqual(check.diagnostics(rows[:2], rows[:2])["different_reviewers"]["both"], 0)

    def test_every_grade_pattern_through_six_runs(self):
        for n in range(1, 7):
            for pattern in product(product((False, True), repeat=2), repeat=n):
                group = check.tasks(run(i, a, b) for i, (a, b) in enumerate(pattern))
                summary = check.pair_summary(group)
                self.assertEqual(summary.get("pairs", 0), comb(sum(a for a, b in pattern), 2))
                self.assertEqual(summary.get("both_pass", 0), comb(sum(a and b for a, b in pattern), 2))

    def test_snapshot(self):
        result = json.loads((check.HERE / "results.json").read_bytes())
        self.assertEqual(check.primary(check.expand(result["profiles"])), result["primary"])
        self.assertEqual(result["primary"]["thresholds"]["2"], dict(
            tasks=76, both=35, neither=34, computed_only=5, human_only=2))
        self.assertEqual(result["primary"]["pairs"]["task_then_pair"], "923/1200")
        self.assertEqual(result["sensitivity"]["review_pairs"], result["primary"]["pairs"])

    @unittest.skipUnless(ONLINE, "pass --online to verify the source by SQL")
    def test_sql_on_original_reviews(self):
        # No reuse of the Python grouping, filtering or pair selection code.
        source = json.loads(check.fetch(check.REVIEW + "traces_reviews.json", check.REVIEW_HASH))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE reviews(task TEXT, run TEXT, c INTEGER, h INTEGER)")
        db.executemany("INSERT INTO reviews VALUES(?,?,?,?)", [
            (r["task_id"], r["run_id"], r["computed_outcome"] == "solved",
             r["human_outcome"] == "solved") for r in source["records"]])
        db.execute("CREATE VIEW runs AS SELECT DISTINCT * FROM reviews")
        db.execute("""CREATE VIEW panel AS SELECT task, COUNT(*) n, SUM(c) c, SUM(h) h,
                      SUM(c*h) yes FROM runs GROUP BY task""")
        self.assertEqual(db.execute("SELECT COUNT(*) FROM runs").fetchone()[0], 296)
        self.assertEqual(db.execute("""SELECT c>=2,h>=2,count(*) FROM panel WHERE n>=2
                                       GROUP BY 1,2 ORDER BY 1,2""").fetchall(),
                         [(0, 0, 34), (0, 1, 2), (1, 0, 5), (1, 1, 35)])
        counts = db.execute("SELECT c,yes FROM panel WHERE c>=2").fetchall()
        self.assertEqual(sum(comb(c, 2) for c, _ in counts), 93)
        self.assertEqual(sum(comb(y, 2) for _, y in counts), 71)
        rates = [Fraction(comb(y, 2), comb(c, 2)) for c, y in counts]
        self.assertEqual(sum(rates) / len(rates), Fraction(923, 1200))
        self.assertEqual((rates.count(1), rates.count(0)), (28, 5))


if __name__ == "__main__":
    unittest.main()
