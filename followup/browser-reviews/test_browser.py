"""Test numerical checks offline and independently recount the pinned inputs with SQL."""

from collections import Counter
from fractions import Fraction as Q
from itertools import combinations, permutations, product
import json
from pathlib import Path
import sqlite3
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from archive import AGENT, HUMAN, check, groups, manifest, tables
from counts import approvals, baseline, chance, count, later, review, summary, validate

ONLINE = "--online" in sys.argv
if ONLINE:
    sys.argv.remove("--online")
DATA = json.loads((HERE / "results.json").read_text())


class Checks(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(sum(b - a + 1 for f in manifest() for a, b, _ in f["parts"]), 67187)
        with self.assertRaises(ValueError):
            check(b"abc", 3, "0" * 64)

    def test_reject_bad_histogram(self):
        for hist in [
            [[2, 3, 1]],
            [[2, 1, 2], [2, 1, 1]],
            [[3, -1, 2]],
            [[3, 2, 0]],
            [[3, True, 1]],
        ]:
            with self.assertRaises(ValueError):
                validate(hist)

    def test_missing_or_repeated_reader(self):
        r = dict(zip(AGENT, ("test--1", 1.0, 1)))
        h = dict(zip(HUMAN, ("test--1", "a", "Correct", "Correct", 0.8, "agree")))
        p = dict(h, annotator="b")
        for tt, hh in [
            ([r], [h]),
            ([r], [h, h]),
            ([r, r], [p, h]),
            ([], [p, h]),
            ([r], [h, dict(p, human_judgement_outcome="unclear")]),
            ([r], [h, dict(p, human_process_score=float("nan"))]),
            ([dict(r, uv_outcome_success=True)], [h, p]),
        ]:
            with self.assertRaises(ValueError):
                groups(tt, hh)
        valid = groups([r], [h, p])
        self.assertEqual(count(valid[0][3], 2), 2)

    def test_one_reader_must_approve_both(self):
        panel = {1: (True, False, True, ""), 2: (False, True, True, "agree")}
        self.assertEqual([count(panel, i) for i in range(3)], [1, 0, 1])
        self.assertEqual(later([("x", 0, 0.9, panel)])["panels"], {})

    def test_every_order(self):
        for n in (2, 3):
            for k in range(n + 1):
                choices = [int(j < k) for j in range(n)]
                scores = review([[n, k, 1]])
                for cap, label in [(1, "one"), (2, "two")]:
                    observations = [all(p[:cap]) for p in permutations(choices)]
                    self.assertEqual(
                        Q(scores[label + "_mean"]), Q(sum(observations), len(observations))
                    )
                    self.assertEqual(
                        scores[label + "_range"], [min(observations), max(observations)]
                    )

    def test_random_replay(self):
        for n in range(1, 9):
            for k, m in product(range(n + 1), repeat=2):
                out = Counter(sum(i < k for i in sample) for sample in combinations(range(n), m))
                self.assertEqual(chance(n, k, m), {i: Q(c, out.total()) for i, c in out.items()})
        # Matching one pair and one triple. Favorable units: 1/3 and 1/2.
        tail = baseline([[2, 2, 1], [3, 1, 1]], [[2, 0, 2], [3, 3, 1]], True)
        self.assertEqual(Q(tail["expected"]), Q(5, 6))
        self.assertEqual(Q(tail["at_least_target"]), Q(2, 3))

    def test_grouped(self):
        self.assertEqual(summary(DATA["frequencies"]), DATA["policy"])
        p = DATA["policy"]
        self.assertEqual(
            [p["uv_pass"][k]["all_pass"] for k in ["outcome", "binary", "score"]], [11, 10, 8]
        )
        for k, value in [("runs_only", Q(54, 13)), ("match_reviews", Q(1151, 264))]:
            self.assertEqual(Q(p["sampling_binary"][k]["expected"]), value)

    def test_masked_review_later(self):
        self.assertEqual(
            DATA["after_rejection"]["high"]["panels"], dict(disagree=4, agree=2, split=2)
        )
        self.assertEqual(DATA["after_rejection"]["low"]["panels"], dict(disagree=1, split=5))

    def test_paper_agreement(self):
        self.assertEqual(DATA["agreements"]["exactly_two"], 103)
        self.assertEqual(
            [
                round(100 * DATA["agreements"][k]["agree"] / 103, 1)
                for k in ("outcome", "binary", "score")
            ],
            [79.6, 72.8, 68.9],
        )

    @unittest.skipUnless(ONLINE, "Use --online to verify the public archive")
    def test_sql(self):
        m, h = tables()
        db = sqlite3.connect(":memory:")
        db.execute("create table t(task primary key, score, passed)")
        db.execute(
            "create table a(task, reviewer, result, process, rating, later, primary key(task, reviewer))"
        )
        db.executemany("insert into t values(?,?,?)", zip(*(m[k].to_pylist() for k in AGENT)))
        db.executemany("insert into a values(?,?,?,?,?,?)", zip(*(h[k].to_pylist() for k in HUMAN)))
        db.execute("""create view joined as select t.task, passed, score, count(*) n,
          sum(result='Correct') outcome,
          sum(result='Correct' and process='Correct') binary,
          sum(result='Correct' and rating >= 0.8) rated,
          sum(later='agree') yes, sum(later='disagree') no
          from a join t using(task) group by t.task""")
        self.assertEqual(
            db.execute("select count(*), sum(n), min(n), max(n) from joined").fetchone(),
            (106, 215, 2, 3),
        )
        filters = dict(
            uv_pass="passed=1",
            uv_pass_perfect="passed=1 and score=1",
            uv_pass_high="passed=1 and score>=0.8",
            uv_reject_high="passed=0 and score>=0.8",
            uv_reject_low="passed=0 and score<0.8",
        )
        for tag, rule in filters.items():
            for key in ["outcome", "binary", "score"]:
                col = "rated" if key == "score" else key
                query = f"SELECT n,{col},count(*) FROM joined WHERE {rule} GROUP BY n,{col} ORDER BY n,{col}"
                self.assertEqual(
                    [list(r) for r in db.execute(query)], DATA["frequencies"][tag][key]
                )
        for k in ["high", "low"]:
            rule = filters["uv_reject_" + k]
            query = f"""select case when yes=n then 'agree' when no=n then 'disagree'
             when yes+no<n then 'incomplete' else 'split' end label,count(*) from joined
             where binary=n and {rule} group by label"""
            self.assertEqual(dict(db.execute(query)), DATA["after_rejection"][k]["panels"])
        db.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
