"""Use synthetic responses only. No requests, screens or grades go in reader forms."""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("followup_check", Path(__file__).with_name("check.py"))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class ReviewTests(unittest.TestCase):
    def test_selection(self):
        transitions, episodes = audit.recount()
        sample = audit.match(episodes)
        self.assertEqual(len({r["episode"] for r in sample}), 236)
        self.assertEqual({r["episode"] for r in sample if r["role"] == "changed"},
                         {sig for sig, group in episodes.items() if group[0]["move"] != "0"})
        for case, control in zip(sample[::2], sample[1::2]):
            for field in ("pair", "domain", "model", "before"):
                self.assertEqual(case[field], control[field])
            self.assertEqual(control["movement"], "0")
        self.assertEqual(sum(r["both"] == "keep" for r in transitions), 109)

    def test_blind_forms(self):
        sample = audit.match(audit.recount()[1])
        with self.assertRaises(ValueError):
            audit.packet(sample, audit.HERE / "private")
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "study"
            audit.packet(sample, dest)
            with self.assertRaises(ValueError):
                audit.compare(dest)
            ids = {r["case"] for r in audit.read(dest / "coordinator.csv")}
            for name in ("reader-a.csv", "reader-b.csv"):
                path = dest / name
                rows = audit.read(path)
                self.assertEqual({r["case"] for r in rows}, ids)
                for r in rows:
                    self.assertEqual(r, dict(case=r["case"], verdict="", evidence_pointer="", reason=""))
                    r.update(verdict="met", evidence_pointer="file", reason="synthetic")
                if name == "reader-b.csv":
                    rows[0]["verdict"] = "unclear"
                path.write_bytes(audit.render(rows))
            report = io.StringIO()
            with contextlib.redirect_stdout(report):
                audit.compare(dest)
            self.assertIn("235 / 236", report.getvalue())
            self.assertIn(rows[0]["case"], report.getvalue())


if __name__ == "__main__":
    unittest.main()
