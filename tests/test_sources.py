"""Check real file handling without a network. Optional tests use a local release."""
from copy import deepcopy
from io import BytesIO
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import verify
from verify import analyze, derive, source

PREFIX = "provenance/correction-1/"
RECEIPT = PREFIX + "receipt.json"
CORRECTED = PREFIX + "corrected-summary.json"


def encode(value):
    return json.dumps(value, sort_keys=True).encode()


class TransferTests(unittest.TestCase):
    """One synthetic correction in a PAX archive. Only curl is simulated."""

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cache = Path(temp.name)
        self.root = "test/example/task-042/"
        self.folder = self.cache / "json" / self.root
        early = {"cum_reward": 0.25, "n_steps": 2}
        late = {"cum_reward": 0.75, "n_steps": 2, "repair_provenance": {
            "kind": "judge_retry", "original_sha256": source.digest(encode(early))}}
        row = {"model": "example", "archive": "archives/test/example.tar", "task_id": 42,
               "correction_layers": 1, "reward": 0.75, "n_steps": 2}
        receipt = {"task_id": 42, "status": "finished", "original_files_unchanged": True,
                   "old_reward": 0.25, "reward": 0.75, "at": "2026-01-02T03:04:05+00:00"}
        docs = {source.EARLY: early, source.LATEST: late, "selection.json": row,
                "outcome/task_info.json": {"score": 0.75}, RECEIPT: receipt, CORRECTED: late,
                PREFIX + "corrected-task-info.json": {"score": 0.75}}
        parts = {}
        stream = BytesIO()
        with tarfile.open(fileobj=stream, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for name, doc in docs.items():
                body = encode(doc)
                item = tarfile.TarInfo(self.root + name)
                item.pax_headers = {"mtime": "0.1"}
                item.size = len(body)
                start = archive.offset
                parts[name] = (start, start + 1536 + len(body) - 1, source.digest(body))
                archive.addfile(item, BytesIO(body))
        self.record = row, 1, parts
        self.blob = stream.getvalue()

    def recover(self, online=False):
        return source.recover(source.PublicFiles(self.cache, not online), self.root, self.record,
                              len(self.blob))

    def response(self, args, **kwargs):
        self.assertEqual(args[0:2], ["curl", "-q"])
        self.assertEqual(args[-1], source.ROOT + self.record[0]["archive"])
        lo, hi = map(int, args[args.index("--range") + 1].split("-"))
        headers = Path(args[args.index("-D") + 1])
        headers.write_bytes(f"HTTP/2 206\r\nContent-Range: bytes {lo}-{hi}/{len(self.blob)}\r\n".encode())
        return subprocess.CompletedProcess(args, 0, self.blob[lo:hi + 1])

    def populate(self):
        with patch.object(source.subprocess, "run", side_effect=self.response) as transfer:
            docs = self.recover(online=True)
            self.assertEqual(transfer.call_count, 1)
        return docs

    def events(self, docs):
        return derive.verify_events(self.root, self.record[0], self.record[2], docs)

    def test_online_range_then_offline_replay(self):
        with patch.object(source.PublicFiles, "get", side_effect=AssertionError("network")):
            with self.assertRaisesRegex(ValueError, "missing"):
                self.recover()
        docs = self.populate()
        self.assertEqual(self.recover(), docs)
        self.assertEqual(self.events(docs), [(1, "judge_retry", 0.25, 0.75)])
        self.assertFalse((self.folder / PREFIX / "corrected-task-info.json").exists())

    def test_no_whole_archive_or_out_of_bounds_request(self):
        store = source.PublicFiles(self.cache, offline=False)
        with patch.object(source.subprocess, "run", side_effect=AssertionError("network")):
            for span in (None, (-1, 2, 10), (0, 10, 10), (0, 3_000_000, 4_000_000)):
                with self.subTest(span=span), self.assertRaises(ValueError):
                    store.get(self.record[0]["archive"], span)

    def test_reject_whole_archive_response(self):
        def ignored_range(args, **kwargs):
            Path(args[args.index("-D") + 1]).write_bytes(b"HTTP/2 200\r\n")
            return subprocess.CompletedProcess(args, 0, self.blob)

        with patch.object(source.subprocess, "run", side_effect=ignored_range):
            with self.assertRaisesRegex(OSError, "unverified transfer"):
                self.recover(online=True)
        self.assertFalse(self.folder.exists())

    def test_wrong_member_and_content(self):
        span = self.record[2][source.EARLY]
        with self.assertRaises(ValueError):
            source.unpack_member(self.blob, 0, self.root + source.LATEST, span)
        self.blob = self.blob.replace(b"0.25", b"0.24", 1)
        with self.assertRaisesRegex(ValueError, "member"):
            self.populate()
        self.assertFalse((self.folder / source.EARLY).exists())

    def test_cached_receipt_and_score_changes(self):
        self.populate()
        for name, field, value in [(RECEIPT, "status", "failed"), (RECEIPT, "task_id", 43),
                                   (source.EARLY, "cum_reward", 0.24),
                                   (source.LATEST, "cum_reward", 0.76),
                                   ("outcome/task_info.json", "score", 0.76)]:
            with self.subTest(name=name, field=field):
                path = self.folder / name
                original = path.read_bytes()
                path.write_bytes(encode(dict(json.loads(original), **{field: value})))
                with self.assertRaisesRegex(ValueError, "damaged"):
                    self.recover()
                path.write_bytes(original)

    def test_receipt_semantics_after_parsing(self):
        docs = self.populate()
        for name, field, value in [(RECEIPT, "task_id", 43), (RECEIPT, "status", "failed"),
                                   (RECEIPT, "original_files_unchanged", False),
                                   (RECEIPT, "old_reward", 0.24), (RECEIPT, "reward", 0.76),
                                   ("selection.json", "task_id", 43),
                                   ("outcome/task_info.json", "score", 0.76),
                                   (CORRECTED, "cum_reward", 0.76)]:
            with self.subTest(name=name, field=field):
                changed = deepcopy(docs)
                changed[name][field] = value
                with self.assertRaises(ValueError):
                    self.events(changed)

    def test_release_anchor_and_duplicate_keys(self):
        for key in ("ANCHOR", "REVISION", "ROOT", "DATASET"):
            with self.subTest(key=key), patch.object(source, key, "replacement"):
                with self.assertRaisesRegex(ValueError, "source release"):
                    verify.release()
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            source.strict_json(b'{"task_id":42, "task_id":43}')
        for bad in (True, False, -0.1, 1.01, math.inf, math.nan, "0.5"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                derive.grade(bad)


@unittest.skipUnless(os.environ.get("REPLAY_INPUTS"), "set REPLAY_INPUTS to a complete source cache")
class ReleaseTests(unittest.TestCase):
    """Read the supplied cache offline. Only change private temporary copies."""

    @classmethod
    def setUpClass(cls):
        cls.original = Path(os.environ["REPLAY_INPUTS"])
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.cache = Path(temp.name)
        for name in ("SHA256SUMS", "manifest.json", "file_inventory.jsonl.gz"):
            shutil.copyfile(cls.original / name, cls.cache / name)
        shutil.copytree(cls.original / "metadata", cls.cache / "metadata")
        for root in verify.SAMPLE:
            shutil.copytree(cls.original / "json" / root, cls.cache / "json" / root)
        cls.store = source.PublicFiles(cls.cache, offline=True)
        cls.records, cls.lengths = source.catalog(cls.store)

    def test_real_sample(self):
        verify.check_sample(self.store)

    def test_metadata_and_rewritten_release_checksums(self):
        index = "metadata/claude-opus-4.7.jsonl"
        metadata = self.cache / index
        sums = self.cache / "SHA256SUMS"
        original, hashes = metadata.read_bytes(), sums.read_bytes()
        self.addCleanup(metadata.write_bytes, original)
        self.addCleanup(sums.write_bytes, hashes)
        changed = original.replace(b'"task_id": 1,', b'"task_id": 5,', 1)
        if changed == original:
            first, rest = original.split(b"\n", 1)
            changed = encode(dict(json.loads(first), task_id=5)) + b"\n" + rest
        metadata.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "local hash metadata"):
            source.catalog(self.store)
        sums.write_bytes(hashes.replace(source.digest(original).encode(), source.digest(changed).encode()))
        with self.assertRaisesRegex(ValueError, "local hash SHA256SUMS"):
            source.catalog(self.store)

    def test_real_summary_and_receipts(self):
        root = "test/gemma-4-26b-a4b-it/task-073/"
        record = self.records[root]
        for name, field, value in [(source.EARLY, "cum_reward", 0.1), (source.LATEST, "cum_reward", 0),
                                   (RECEIPT, "score", 0), (RECEIPT, "task_id", 74),
                                   ("provenance/correction-2/receipt.json", "original_reward", 0.1)]:
            with self.subTest(name=name, field=field):
                path = self.cache / "json" / root / name
                original = path.read_bytes()
                try:
                    path.write_bytes(encode(dict(json.loads(original), **{field: value})))
                    with self.assertRaisesRegex(ValueError, "damaged"):
                        source.recover(self.store, root, record, self.lengths[record[0]["model"]])
                finally:
                    path.write_bytes(original)

    def test_complete_release_and_silent_numeric_change(self):
        rows = analyze.read_rows(ROOT / "data/observations.csv")
        raw = derive.table(source.PublicFiles(self.original, offline=True))
        verify.check_scores(raw, "all", rows)
        corrected = [r for r in raw if r["corrections"] != "none"]
        verify.check_scores(corrected, "changes", rows)
        # Preserve both rank and band. A projection-only comparison would miss this.
        chosen = next(r for r in corrected if r["old"] < r["new"] < 1 and
                      sum(s["task"] == r["task"] and s["new"] == r["new"] for s in raw) == 1)
        chosen["new"] = math.nextafter(chosen["new"], 1.0)
        self.assertEqual(list(derive.transform(raw)), rows)
        for subset, sample in (("changes", corrected), ("all", raw)):
            with self.subTest(subset=subset), self.assertRaisesRegex(ValueError, "numeric scores"):
                verify.check_scores(sample, subset, rows)


if __name__ == "__main__":
    unittest.main()
