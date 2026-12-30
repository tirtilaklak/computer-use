"""Synthetic, offline tests for the two-reader source screen."""
import gzip
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1] / "followup" / "evidence"
sys.path.insert(0, str(HERE))
import screen


def goal(text, header=screen.HEADER, tail=screen.TAIL):
    size = len(text)
    tag = b"\x8c" + bytes([size]) if size < 256 else b"X" + size.to_bytes(4, "little")
    body = header + tag + text + tail
    return gzip.compress(b"\x80\x04\x95" + len(body).to_bytes(8, "little") + body)


def log(call, reported=None, repeat=True):
    value = repr(call) if reported is None else reported
    if len(value) > 120:
        value = value[:117] + "..."
    lines = [call if repeat else "", "action:", call, "", "line", f" - INFO - step=0 t=0 action={value}"]
    return "\n".join(lines).encode()


class EvidenceTests(unittest.TestCase):
    def test_exact_goal_frames(self):
        for text in (b"one", b"x"*255, b"x"*256, "café".encode()):
            self.assertEqual(screen.request_bytes(goal(text)), text)

    def test_reject_other_frames(self):
        for blob in (goal(b"x", header=b"any"), goal(b"x", tail=b"other"),
                     goal(b""), goal(b"x") + gzip.compress(b"junk")):
            self.assertIsNone(screen.request_bytes(blob))
        with self.assertRaises(ValueError):
            screen.request_bytes(goal(b"x"*65537))

    def test_request_prefix(self):
        for text, expected in ((b"ask", "equal"), (b"ask extra", "prefix"),
                               (b"ask ask", "other"), (b"other ask", "other"), (None, "unrecognized")):
            self.assertEqual(screen.request_kind(text, b"ask"), expected)

    def test_url_ports_only(self):
        rows = [{"task": "A"}, {"task": "A"}, {"task": "B"}, {"task": "B"}]
        stats = screen.versions(rows, [b"http://host:101/a", b"http://host:102/a",
                                      b"https://host:103/q=1", b"https://host:104/q=2"])
        self.assertEqual(stats, dict(repeated_tasks=2, distinct_within_task=4, varying_tasks=2,
                                     varying_after_port_mask=1))

    def test_short_and_truncated_logs(self):
        for n in (5, 120, 400):
            call = "send_msg_to_user('" + "a"*n + "')"
            self.assertEqual(screen.terminal(log(call), 1), (True, call.encode()))
            self.assertEqual(screen.terminal(log(call, repeat=False), 1), (True, None))

    def test_wrong_or_ambiguous_call(self):
        call = "send_msg_to_user('x')"
        self.assertEqual(screen.terminal(log("stop()"), 1), (False, None))
        self.assertEqual(screen.terminal(log(call, repr("send_msg_to_user('y')")), 1), (True, None))
        self.assertEqual(screen.terminal(log(call + " + other()"), 1), (True, None))
        with self.assertRaises(ValueError):
            screen.terminal(log(call), 2)

    def test_step_requires_one_complete_frame(self):
        for size in (3, 256):
            text = b"x"*size
            framed = gzip.decompress(goal(text))
            self.assertTrue(screen.action_match(gzip.compress(framed), text))
            for content in (text, framed*2, framed[:-5], b""):
                self.assertFalse(screen.action_match(gzip.compress(content), text))

    def test_published_totals_and_bad_pair_count(self):
        rows = screen.sample()
        counts = json.loads((HERE / "counts.json").read_bytes())
        screen.validate(counts, rows)
        counts["pairs_by_step_matches"][0] += 1
        with self.assertRaises(ValueError):
            screen.validate(counts, rows)


if __name__ == "__main__":
    unittest.main()
