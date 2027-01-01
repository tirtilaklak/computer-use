"""Offline checks plus an optional SQL join of the public inputs in memory."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import task_overlap as audit

ONLINE = "--online" in sys.argv
if ONLINE:
    sys.argv.remove("--online")


def task(release, key, words=("a", "b"), intent="find", sites=("x", "y")):
    if release == "may":
        rule = {"rubrics": [{"text": w} for w in words]}
    else:
        rule = {"nodes": [{"eval_config": {"rubric": w}} for w in words]}
    return dict(task_id=key, intent=intent, sites=list(sites), eval=rule)


class Crosswalk(unittest.TestCase):
    def test_match_does_not_require_same_id_or_rule_object(self):
        old = audit.index([task("may", "15")], "may")
        new = audit.index([task("november", "2")], "november")
        groups, same = audit.classify({"15"}, old, new)
        self.assertEqual(groups["same_rubrics"], {"15"})
        self.assertEqual(same, 0)

    def test_different_wording_order_or_missing_rubric(self):
        old = audit.index([task("may", "1")], "may")
        for words in [("a",), ("a", "B"), ("b", "a"), ()]:
            new = audit.index([task("november", "1", words)], "november")
            groups, _ = audit.classify({"1"}, old, new)
            self.assertEqual(groups["other_rubrics"], {"1"})
        empty = audit.index([task("may", "1", ())], "may")
        self.assertEqual(audit.classify({"1"}, empty, new)[0]["same_rubrics"], set())

    def test_equal_ids_or_shared_words_do_not_bypass_key(self):
        old = audit.index([task("may", "1")], "may")
        for change in [dict(intent="find "), dict(sites=("y", "x")), dict(sites=("x",))]:
            new = audit.index([task("november", "1", **change)], "november")
            self.assertEqual(audit.classify({"1"}, old, new)[0]["unmatched"], {"1"})

    def test_ambiguities_and_missing_links_stop(self):
        original = task("may", "1")
        for other in [task("may", "1", intent="other"), task("may", "9")]:
            with self.assertRaises(ValueError):
                audit.index([original, other], "may")
        with self.assertRaises(ValueError):
            audit.classify({"unknown"}, {}, {})

    def test_disjoint_bounds_by_enumerating_matchings(self):
        # On an odd task, try every possible unpaired run as well as every pairing.
        def exhaustive(active):
            if len(active) < 2:
                yield 0
                return
            if len(active) % 2:
                yield from exhaustive(active[1:])
            for j in range(1, len(active)):
                for rest in exhaustive(active[1:j] + active[j+1:]):
                    yield rest + int(active[0] and active[j])
        for n in range(2, 9):
            for h in range(n+1):
                profile = dict(tasks=1, both=h, computed_only=n-h, human_only=2, neither=1)
                actual = audit.disjoint(audit.check.expand([profile]))
                counts = list(exhaustive([True] * h + [False] * (n-h)))
                self.assertEqual(actual, dict(tasks=1, automated_passes=n, retained_passes=h,
                                              pairs=n//2, minimum_retained=min(counts),
                                              maximum_retained=max(counts)))
        # An isolated pass cannot pair with another task's pass.
        self.assertEqual(audit.disjoint(audit.check.expand([
            dict(tasks=2, both=1, computed_only=0, human_only=1, neither=1)]))["pairs"], 0)

    def test_offline_replay_and_mutations(self):
        result = json.loads(audit.RESULT.read_bytes())
        audit.verify(result)
        bad = deepcopy(result)
        bad["all_disjoint_pairs"]["maximum_retained"] -= 1
        with self.assertRaises(ValueError):
            audit.verify(bad)
        bad = deepcopy(result)
        bad["strata"]["unmatched"]["summary"]["disjoint_pairs"]["minimum_retained"] += 1
        with self.assertRaises(ValueError):
            audit.verify(bad)
        for key in ("review_rows", "retained_with_different_aliases"):
            bad = deepcopy(result)
            bad["strata"]["same_rubrics"][key] += 1
            with self.assertRaises(ValueError):
                audit.verify(bad)
        bad = deepcopy(result)
        bad["strata"]["other_rubrics"]["summary"]["candidate_pairs"]["both_pass"] += 1
        with self.assertRaises(ValueError):
            audit.verify(bad)

    def test_entire_stratum_swap_preserves_pooled_totals_but_fails(self):
        bad = json.loads(audit.RESULT.read_bytes())
        parts = bad["strata"]
        parts["same_rubrics"], parts["other_rubrics"] = (
            parts["other_rubrics"], parts["same_rubrics"])
        # All within-group arithmetic is still correct and both sums are unchanged.
        self.assertEqual(parts["same_rubrics"]["summary"]["candidate_pairs"]["pairs"], 35)
        with self.assertRaisesRegex(ValueError, "labeled stratum"):
            audit.verify(bad)

    def test_shift_alias_counts_between_groups(self):
        bad = json.loads(audit.RESULT.read_bytes())
        parts = bad["strata"]
        for field in ("pairs_with_different_aliases", "retained_with_different_aliases"):
            parts["same_rubrics"][field] -= 1
            parts["other_rubrics"][field] += 1
            self.assertEqual(parts["same_instruction_and_sites"][field],
                             parts["same_rubrics"][field] + parts["other_rubrics"][field])
        with self.assertRaisesRegex(ValueError, "labeled stratum"):
            audit.verify(bad)

    @unittest.skipUnless(ONLINE, "add --online for a fresh SQL check")
    def test_independent_sql(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        pins = json.loads((HERE / "task-files.json").read_bytes())
        for name in ("may", "november"):
            db.execute("CREATE TABLE " + name + "(tid TEXT PRIMARY KEY, intent TEXT, sites TEXT, "
                       "rubrics TEXT, UNIQUE(intent,sites))")
            for path, checksum in pins[name].items():
                data = json.loads(audit.check.fetch(audit.BASE[name] + path, checksum))
                for item in data:
                    e = item["eval"]
                    words = ([x["text"] for x in e.get("rubrics", [])] if name == "may" else
                             [x["eval_config"]["rubric"] for x in e["nodes"]])
                    db.execute("INSERT INTO " + name + " VALUES (?,?,?,?)", (
                        item["task_id"], item["intent"], json.dumps(item["sites"]), json.dumps(words)))
        db.execute("CREATE TABLE ratings (uid TEXT PRIMARY KEY, tid TEXT, a INTEGER, h INTEGER, who TEXT)")
        reviews = json.loads(audit.check.fetch(audit.check.REVIEW + "traces_reviews.json",
                                              audit.check.REVIEW_HASH))
        for r in reviews["records"]:
            if db.execute("SELECT COUNT(*) FROM ratings WHERE uid=?", (r["run_id"],)).fetchone()[0]:
                self.assertEqual((r["computed_outcome"], r["human_outcome"]), ("unsolved", "unsolved"))
            db.execute("INSERT OR IGNORE INTO ratings VALUES (?,?,?,?,?)",
                       (r["run_id"], r["task_id"], r["computed_outcome"] == "solved",
                        r["human_outcome"] == "solved", r["reviewer"]))
        # Repeated runs cannot affect reviewer-alias counts if all of them failed both ways.
        self.assertEqual(db.execute("SELECT SUM(a), SUM(h) FROM ratings").fetchone(), (159, 146))
        db.execute("""CREATE VIEW linked AS SELECT ratings.*, CASE
                      WHEN n.tid IS NULL THEN 'unmatched'
                      WHEN m.rubrics=n.rubrics AND m.rubrics<>'[]' THEN 'same_rubrics'
                      ELSE 'other_rubrics' END AS g FROM ratings
                      JOIN may m ON m.tid=ratings.tid LEFT JOIN november n
                      ON m.intent=n.intent AND m.sites=n.sites""")
        expected = json.loads(audit.RESULT.read_bytes())["strata"]
        for g in audit.GROUPS:
            s = expected[g]["summary"]
            totals = db.execute("SELECT COUNT(DISTINCT tid),COUNT(*),SUM(a*h) FROM linked WHERE g=?",
                                (g,)).fetchone()
            self.assertEqual(totals, (s["tasks"], s["runs"]["runs"], s["runs"]["both"]))
            pairs = db.execute("""SELECT COUNT(*),SUM(l.h*r.h),SUM(l.who<>r.who),
                                  SUM(l.h*r.h*(l.who<>r.who)) FROM linked l JOIN linked r
                                  ON l.tid=r.tid AND l.uid<r.uid WHERE l.a AND r.a AND l.g=?""",
                               (g,)).fetchone()
            self.assertEqual(pairs, (s["candidate_pairs"]["pairs"], s["candidate_pairs"]["both_pass"],
                                     expected[g]["pairs_with_different_aliases"],
                                     expected[g]["retained_with_different_aliases"]))


if __name__ == "__main__":
    unittest.main()
