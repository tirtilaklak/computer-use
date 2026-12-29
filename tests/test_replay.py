"""Offline regressions, including plausible replacements with rebuilt tables."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import verify
from verify import analyze, derive


class ReplayTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name) / "data"
        self.data.mkdir()
        for name in verify.PINS:
            shutil.copyfile(ROOT / "data" / name, self.data / name)
        self.observations = self.data / "observations.csv"
        self.rows = analyze.read_rows(self.observations)

    def rebuild_manifests(self):
        hashes = {name: sha256((self.data / name).read_bytes()).hexdigest() for name in verify.PINS}
        (self.data / "manifest.json").write_text(json.dumps(hashes))
        (self.data / "SHA256SUMS").write_text("".join(f"{h}  {name}\n" for name, h in hashes.items()))

    def test_offline_replay(self):
        with patch.object(verify.source.PublicFiles, "get", side_effect=AssertionError("network")):
            self.assertEqual(verify.replay(self.data), self.rows)

    def test_replaced_task_across_all_models(self):
        for row in self.rows:
            if row["task"] == 4:
                row["task"] = 5  # Gap in the released task IDs.
        derive.export(self.observations, self.rows)
        with self.assertRaisesRegex(ValueError, "task IDs"):
            verify.check_panel(analyze.read_rows(self.observations))
        with self.assertRaisesRegex(ValueError, "observations.csv"):
            verify.replay(self.data)

    def test_duplicate_key(self):
        self.rows[0] = self.rows[1]
        derive.export(self.observations, self.rows)
        with self.assertRaisesRegex(ValueError, "repeated key"):
            analyze.read_rows(self.observations)

    def test_index_line_swap_preserves_range(self):
        a, b = self.rows[0], self.rows[9]
        a["line"], b["line"] = b["line"], a["line"]
        derive.export(self.observations, self.rows)
        with self.assertRaisesRegex(ValueError, "index line"):
            verify.check_panel(analyze.read_rows(self.observations))

    def test_label_swap_with_regenerated_outputs_and_checksums(self):
        # These rows have the same scores. Even the per-model totals still match.
        a, b = self.rows[:2]
        a["model"], b["model"] = b["model"], a["model"]
        self.rows.sort(key=lambda r: (r["task"], r["model"]))
        derive.export(self.observations, self.rows)
        analyze.save(analyze.read_rows(self.observations), self.data)
        self.rebuild_manifests()
        self.assertEqual((self.data / "results.json").read_bytes(), (ROOT / "data/results.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "observations.csv"):
            verify.replay(self.data)

    def test_omitted_gain_and_loss(self):
        for stage, task, message in [("zero", 41, "gains"), ("full", 84, "loss")]:
            with self.subTest(task=task):
                rows = [dict(r) for r in self.rows]
                row = next(r for r in rows if r["task"] == task and
                           r["episode_band"] == stage and
                           (r["selected_band"] == "full") != (stage == "full"))
                row.update(move=0, selected_band=stage)
                with self.assertRaisesRegex(ValueError, message):
                    verify.check_panel(rows)

    def test_conflicting_duplicate_identity(self):
        dup = next(r for r in self.rows if r["task"] == 90 and r["selected_band"] == "full")
        dup["interim_band"] = "partial"
        with self.assertRaisesRegex(ValueError, "conflicting copies"):
            verify.check_panel(self.rows)
        dup["pair"] = "0" * 64
        derive.export(self.observations, self.rows)
        with self.assertRaisesRegex(ValueError, "conflict"):
            analyze.read_rows(self.observations)

    def test_altered_task_list_with_unchanged_counts(self):
        path = self.data / "results.json"
        report = json.loads(path.read_bytes())
        report["screen"][1]["enter"][0] = 42
        path.write_text(json.dumps(report))
        self.rebuild_manifests()
        with self.assertRaisesRegex(ValueError, "threshold 2"):
            verify.check_tables(self.rows, report, self.data)
        with self.assertRaisesRegex(ValueError, "results.json"):
            verify.replay(self.data)

    def test_every_published_file_has_an_independent_pin(self):
        for name in ("observations.csv", "tasks.csv", "thresholds.csv", "results.json",
                     "targets.csv", "witness.csv"):
            with self.subTest(name=name):
                path = self.data / name
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                self.rebuild_manifests()
                with self.assertRaisesRegex(ValueError, name):
                    verify.replay(self.data)
                path.write_bytes(original)

    def test_generated_table_must_also_match(self):
        save = analyze.save

        def changed(rows, out):
            save(rows, out)
            (out / "thresholds.csv").write_bytes(b"changed\n")

        with patch.object(analyze, "save", changed), self.assertRaisesRegex(ValueError, "thresholds.csv"):
            verify.replay(self.data)

    def test_optimized_cli_rejects_rebuilt_release(self):
        # Run a copy of the actual CLI outside the working tree.
        dest = self.data.parent
        for script in (ROOT / "audit").glob("*.py"):
            (dest / "audit").mkdir(exist_ok=True)
            shutil.copyfile(script, dest / "audit" / script.name)
        shutil.copyfile(ROOT / "verify.py", dest / "verify.py")
        self.rows[0]["episode"] = "e" * 64
        derive.export(self.observations, self.rows)
        analyze.save(analyze.read_rows(self.observations), self.data)
        self.rebuild_manifests()
        result = subprocess.run([sys.executable, "-IBO", str(dest / "verify.py")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("SHA-256 mismatch for observations.csv", result.stderr)

    def test_source_flags_are_explicit(self):
        for args in (["--online"], ["--subset", "changes"], ["--inputs", ".", "--witness"],
                     ["--inputs", ".", "--subset", "sample", "--targets", "."]):
            with self.subTest(args=args):
                proc = subprocess.run([sys.executable, "-IB", str(ROOT / "verify.py"), *args],
                                      capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertIn(b"error:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
