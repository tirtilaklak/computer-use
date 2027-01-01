"""Offline checks of four platform aggregates against public release totals."""
import json
from pathlib import Path
import unittest


class Check(unittest.TestCase):
    def test_groups(self):
        text = Path(__file__).with_name("web-result.txt").read_text()
        rows = json.JSONDecoder().raw_decode(text)[0]
        self.assertEqual(set(rows), {"Web","Mobile","Ubuntu","Windows"})
        for field,expected in [("traces",1019),("tasks",656),("successes",440)]:
            self.assertEqual(sum(r[field] for r in rows.values()), expected)
        for r in rows.values():
            self.assertTrue(0 <= r["two_successful_agents"] <= r["two_successes"] <= r["two_runs"] <= r["tasks"] <= r["traces"])
            self.assertTrue(r["two_successful_agents"] <= r["two_agents"] <= r["two_runs"])
            self.assertTrue(r["two_successes"] <= r["one_success"] <= r["successes"])
        self.assertEqual([rows["Web"][x] for x in ("traces","tasks","one_success","two_runs")], [166,166,98,0])
        self.assertEqual(rows["Ubuntu"]["two_successes"] - rows["Ubuntu"]["two_successful_agents"], 1)


if __name__ == "__main__":
    unittest.main()
