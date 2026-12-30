"""Synthetic data only. No external recordings or results."""
import tempfile
import unittest
from pathlib import Path

from check import assign, analyze, assess, grouping


def synthetic(n=8, winner="plain"):
    study = assign(n, 2, "paid")
    for person in study["people"]:
        person["status"] = "eligible"
        for s in person["sessions"]:
            method, group = s["arm"].split("-")
            s.update(prep=300, review=3300)
            if method == winner:
                s["examples"].append(dict(task=study[group][0], recording=20, inventory=30 if group=="A" else 32,
                                          votes=[[21,1,1,1],[22,1,1,1]]))
    return study


class Check(unittest.TestCase):
    def test_rates_and_no_individual_output(self):
        for label, delta in [("plain",-1),("group",1),(None,0)]:
            r = analyze(synthetic(winner=label))
            self.assertEqual(r["paired_mean_change"], delta)
            self.assertEqual(r["paired_median_change"], delta)
            self.assertEqual(r["curator_hours_per_method"], 8)
            self.assertNotIn("people", r)
            self.assertNotIn("votes", str(r))

    def test_reviews(self):
        yes, no = [20,1,1,1], [21,1,1,0]
        self.assertTrue(assess([yes,no,[22,1,1,1]], set()))
        self.assertFalse(assess([yes,no,[22,1,1,0]], set()))
        for votes in ([yes,no], [yes,yes], [yes,[21,1,1,1],no], [yes,[22,1,1,1]]):
            with self.assertRaises(ValueError):
                assess(votes, {22})

    def test_attrition(self):
        self.assertIn("withheld", analyze(synthetic(4)))
        self.assertNotIn("withheld", analyze(synthetic(5)))
        d = synthetic(8, None)
        d["people"][0]["sessions"][0]["prep"] -= 1
        d["people"][1]["sessions"][1]["prep"] += 1
        d["people"][2]["status"] = "not_independent"
        for s in d["people"][2]["sessions"]:
            s.update(prep=0,review=0)
        r = analyze(d)
        self.assertEqual(r["exclusions"], dict(wrong_duration=2, not_independent=1))
        self.assertEqual(r["curator_hours_per_method"], 5)
        d["people"][3]["status"] = "withdrawn"
        with self.assertRaises(ValueError):
            analyze(d)
        for s in d["people"][3]["sessions"]:
            s.update(prep=0,review=0)
        self.assertNotIn("plain_per_hour", analyze(d))

    def test_alias_and_review_rejections(self):
        d = synthetic()
        for person in d["people"]:
            s = next(s for s in person["sessions"] if s["examples"])
            row = s["examples"][0]
            s["examples"].extend([dict(row, recording=25),
                                  dict(row, recording=26, inventory=31 if row["task"]==1 else 33, votes=[[21,0,1,1],[22,0,1,1]])])
        r = analyze(d)
        self.assertEqual((r["plain_selected"], r["plain_rejected"], r["plain_per_hour"]), (24,16,1))
        self.assertIsNone(r["grouped_rejected_fraction"])

    def test_withdrawal(self):
        d = synthetic(5)
        p = d["people"][1]
        p["status"] = "withdrawn"
        with self.assertRaises(ValueError):
            analyze(d)
        for s in p["sessions"]:
            s.update(prep=0, review=0, examples=[])
        self.assertIn("withheld", analyze(d))
        p["status"] = "missing_session"
        self.assertIn("withheld", analyze(d))

    def test_cross_pool_alias(self):
        d = synthetic()
        for p in d["people"]:
            for slot in p["sessions"]:
                for item in slot["examples"]:
                    item["inventory"]=2
        with self.assertRaises(ValueError):
            analyze(d)

    def test_assignment(self):
        for case in range(6):
            d = synthetic()
            p, q = d["people"][:2]
            session = next(s for s in p["sessions"] if s["examples"])
            if case == 0: d["A"] = d["B"]
            if case == 1: q["sessions"] = p["sessions"]
            if case == 2: q["id"] = p["id"]
            if case == 3: session["examples"] *= 2
            if case == 4: session["examples"][0]["task"] = 99
            if case == 5: session["review"] = True
            with self.assertRaises(ValueError):
                analyze(d)

    def test_exact_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("a","b","c","d"):
                (root/name).mkdir()
                (root/name/("other" if name=="d" else "file")).write_bytes(
                    b"XX" if name=="b" else b"XY")
            self.assertEqual(grouping(root,list("abcd")), [[1,3],[2],[4]])
            (root/"a"/"alias").symlink_to(root/"b")
            for path in ("a","..","/"):
                with self.assertRaises(ValueError):
                    grouping(root,[path])


if __name__ == "__main__":
    unittest.main()
