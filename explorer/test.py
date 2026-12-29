"""Check the offline page against all rows in the public observations."""
import csv
from hashlib import sha256
from html.parser import HTMLParser
import json
import unittest

from build import BASE, CATALOG, HERE, MODELS, REVISION, ROWS, compact, compile_tasks, render, validate


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.labels = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if "href" in attrs:
            self.links.append(attrs["href"])
        for name in ["for", "aria-labelledby", "aria-describedby"]:
            if name in attrs:
                self.labels.extend(attrs[name].split())
        if "src" in attrs or tag in ["iframe", "object", "link", "embed"]:
            self.assets.append(tag)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = json.loads(CATALOG.read_text(encoding="utf-8"))
        cls.html = (HERE / "Start.html").read_text(encoding="utf-8")
        cls.page = Page()
        cls.page.feed(cls.html)

    def test_reproducible(self):
        self.assertEqual((HERE / "Start.html").read_bytes(), render(self.tasks).encode("utf-8"))
        self.assertNotRegex(self.html, r"@@[A-Z]+@@")

    def test_offline(self):
        self.assertEqual(self.page.assets, [])
        self.assertEqual([h for h in self.page.links if not h.startswith("#")],
                         [f"{BASE}/tree/{REVISION}"])
        self.assertIn("connect-src 'none'", self.html)
        self.assertNotRegex(self.html, r"(?i)\b(fetch|localStorage|sessionStorage|indexedDB|sendBeacon|XMLHttpRequest)\b")
        self.assertNotRegex(self.html, r"(?i)file://|\.csv|[a-f0-9]{64}|@[^@\s]+\.[a-z]+")

    def test_identifiers(self):
        self.assertEqual(len(set(self.page.ids)), len(self.page.ids))
        # The practice prompt is inserted after a task is selected.
        self.assertEqual(set(self.page.labels) - set(self.page.ids), {"prompt"})
        self.assertIn('id="prompt"', self.html)

    def test_catalog(self):
        self.assertEqual(CATALOG.read_bytes(), compact(compile_tasks()).encode("utf-8"))
        self.assertEqual(sha256(CATALOG.read_bytes()).hexdigest(),
                         "6885651540d9510d86d2c042fd12ea00264ed6c128d149b5048b79daf5a130bb")

    def test_all_rows(self):
        with ROWS.open(encoding="utf-8", newline="") as source:
            rows = list(csv.DictReader(source))
        by_key = {(int(r["task"]), r["model"]): r for r in rows}
        self.assertEqual(len(by_key), len(rows))
        self.assertEqual(len(rows), 2700)
        bands = {"Z": "zero", "P": "partial", "F": "full"}
        for task in self.tasks:
            records = []
            for pos, model in enumerate(MODELS):
                row = by_key.pop((task["id"], model))
                self.assertEqual(int(row["line"]), task["line"])
                self.assertEqual(row["episode_band"], bands[task["beside"][pos]])
                self.assertEqual(row["selected_band"], bands[task["published"][pos]])
                if row["episode"] not in records:
                    records.append(row["episode"])
                self.assertEqual(task["records"][pos], "ABCDEFGHI"[records.index(row["episode"])])
        self.assertFalse(by_key)

    def test_schema(self):
        validate(self.tasks)
        for bad in [{"extra": True}, {"line": 0}, {"published": "123456789"},
                    {"records": "AAAAAAAAA"}, {"beside": "F"}]:
            tasks = [dict(task) for task in self.tasks]
            tasks[43].update(bad)
            with self.assertRaises(ValueError):
                validate(tasks)


if __name__ == "__main__":
    unittest.main()
