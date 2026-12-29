"""Optional additional transfer. Verify evaluation scores without keeping task text."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
from source import PublicFiles, LATEST, catalog, unpack_member, require, strict_json, digest
from derive import grade, export
import csv


def inspect(store, source):
    records, lengths = catalog(source)
    log = store.cache / "outcomes.tsv"
    previous = {}
    if log.is_file():
        for line in log.read_text().splitlines():
            k, pin, score = line.split("\t")
            require(k not in previous, "repeat")
            previous[k] = pin, float(score)
    def check(root):
        row, _, parts = records[root]
        name = "outcome/task_info.json"
        a, b, h = parts[name]
        summary = (source.cache / "json" / root / LATEST).read_bytes()
        require(digest(summary) == parts[LATEST][2], root)
        doc = strict_json(summary)
        require(not doc.get("err_msg") and grade(doc["cum_reward"]) == row["reward"], root)
        path = source.cache / "json" / root / name
        if root in previous:
            require(previous[root] == (h, row["reward"]), root)
            return root, h, row["reward"], True
        if path.is_file():
            payload = path.read_bytes()
        else:
            require(0 < b-a+1 <= 11_000_000, root)
            block = store.get(row["archive"], (a,b,lengths[row["model"]]), episode=True)
            payload = unpack_member(block,a,root+name,(a,b,h))
        require(digest(payload) == h, root)
        value = grade(strict_json(payload)["score"])
        require(value == row["reward"], (root,"inconsistent outcome score"))
        return root, h, value, False
    with ThreadPoolExecutor(max_workers=2) as pool, log.open("a",buffering=1) as stream:
        for n,(key, h, score, seen) in enumerate(pool.map(check,sorted(records)),1):
            if not seen:
                print(key, h, score, sep="\t",file=stream)
            if n % 100 == 0:
                print(n,"outcomes checked",flush=True)
    require(n == 2700, n)
    print("Verified",n,"selected task scores. Use an empty report directory for a fresh check.")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("cache",type=Path)
    args.add_argument("report",type=Path)
    options = args.parse_args()
    options.report.mkdir(parents=True,exist_ok=True)
    inspect(PublicFiles(options.report,False),PublicFiles(options.cache,True))
