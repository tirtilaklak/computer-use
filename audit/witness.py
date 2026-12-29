"""Byte-check the seven selected-score tasks with two passing labels but one episode.

Transfers are optional. No files are extracted or executed. Run only after the
primary index is present. Each transfer is one contiguous episode, not a whole
model archive. Preserve only counts and checksums.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import json
from source import PublicFiles, catalog, unpack_member, require, digest
from derive import signature, export


def inspect(store):
    records, lengths = catalog(store)
    choices = defaultdict(list)
    for root, (row, _, parts) in records.items():
        if row["success"]:
            items = {k: v for k, v in parts.items() if k.startswith("episode/")}
            sig = signature([(k, end-start+1-1536, pin) for k, (start, end, pin) in items.items()])
            choices[row["task_id"]].append((sig, root, row, items))
    checks = []
    for task, group in sorted(choices.items()):
        if len(group) < 2 or len({x[0] for x in group}) != 1:
            continue
        first = None
        for sig, root, row, items in sorted(group):
            lo = min(v[0] for v in items.values())
            hi = max(v[1] for v in items.values())
            require(hi-lo < 48_000_000 and len(checks) < 14, task)
            blob = store.get(row["archive"], (lo, hi, lengths[row["model"]]), episode=True)
            members = {}
            for name, entry in items.items():
                content = unpack_member(blob, lo, root+name, entry)
                members[name] = content
            if first is None:
                first = members
            else:
                require(first == members, task)
            checks.append(dict(task=task, model=row["model"], start=lo, end=hi, members=len(items),
                               bytes=sum(map(len, members.values())), identity=sig, range_sha256=digest(blob)))
            print(task, row["model"], len(items), sig[:12], flush=True)
    require(len(checks) == 14, "unexpected comparison count")
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    export(args.out, inspect(PublicFiles(args.cache, False)))
