"""Run with python3 -IBO followup/selective/test_check.py."""
from itertools import product
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import sources


class Rules(unittest.TestCase):
    def test_all_subsets(self):
        names = [check.PRO, check.OMNI] + [f"other-{n}" for n in range(7)]
        for shared in (False, True):
            for bits in product((False, True), repeat=9):
                passing = {name for name, bit in zip(names, bits) if bit}
                compare = Mock(return_value=shared)
                ids = {check.PRO if shared and n == check.OMNI else n for n in passing}
                self.assertEqual(check.selective(passing, compare), len(ids) >= 2)
                self.assertEqual(compare.call_count, int(passing == check.VARIANTS))

    def test_unexpected_sharing(self):
        rows = next(iter(check.panel().values()))
        a, b = sorted(rows.keys() - check.VARIANTS)[:2]
        rows[a]["episode"] = rows[b]["episode"]
        rows[a]["pair"] = rows[b]["pair"]
        with self.assertRaisesRegex(ValueError, "unexpected sharing"):
            check.audit({1: rows})

    def test_wrong_fingerprint(self):
        rows = next(iter(check.panel().values()))
        a, b = sorted(rows.keys() - check.VARIANTS)[:2]
        rows[a]["pair"] = rows[b]["pair"]
        with self.assertRaisesRegex(ValueError, "partition mismatch"):
            check.audit({1: rows})

    def test_original(self):
        expected = json.loads((check.HERE / "results.json").read_bytes())
        result = check.audit(check.panel())
        self.assertEqual(result, expected["original"])
        self.assertEqual(result["counts"]["episode_checks"], 9)
        self.assertEqual(result["decisions"]["selective_inventory"],
                         dict(tp=114, tn=186, fp=0, fn=0))

    def test_equal_steps_and_distinct_files(self):
        rows = [{1: dict(inventory=i, trajectory=i, steps=10, full=True)} for i in range(3)]
        counts = sources.compare_later(rows, {1})
        self.assertEqual(counts["step_merge_errors"], 1)
        self.assertEqual(counts["equal_steps_both_full"], 3)
        self.assertEqual(counts["step_errors_at_two"], 0)
        self.assertEqual(sources.compare_later(rows[:2], {1})["step_errors_at_two"], 1)

    def test_integrity(self):
        store = sources.Indexes("example", "revision")
        with patch.object(sources.subprocess, "check_output", return_value=b"changed") as get:
            with self.assertRaisesRegex(ValueError, "checksum"):
                store.fetch("manifest.json", "0" * 64)
            with self.assertRaisesRegex(ValueError, "unexpected file"):
                store.fetch("archive.tar.zst", "0" * 64)
            self.assertEqual(get.call_count, 1)


if __name__ == "__main__":
    unittest.main()
