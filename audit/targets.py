"""Check whether each changed task uses the same target evaluation across the panel."""
import argparse
from collections import defaultdict
from pathlib import Path
import json
from source import PublicFiles, catalog, unpack_member, require, digest, strict_json
from derive import export


def inspect(data, store):
    rows, lengths = catalog(data)
    tasks = defaultdict(list)
    files = []
    for root, (row, _, parts) in sorted(rows.items()):
        if row["method"] != "offline_v060_regrade":
            continue
        prefix = "provenance/correction-1/"
        pin = parts[prefix+"receipt.json"][2]
        path = data.cache / "json" / root / prefix / "receipt.json"
        raw = path.read_bytes()
        require(digest(raw) == pin, root)
        receipt = strict_json(raw)
        member = prefix + "target-task.json"
        lo, hi, h = parts[member]
        tasks[row["task_id"]].append((row["model"], root, member, lo, hi, h, receipt["target_eval_sha256"],
                                     receipt["revision"], row["archive"]))
    require(len(tasks) == 35, "task count")
    for task, group in sorted(tasks.items()):
        require(len(group) == 9 and len({r[6] for r in group}) == 1, task)
        seen = set()
        for model, root, member, lo, hi, h, ev, revision, archive in group:
            if h in seen:
                continue
            seen.add(h)
            f = store.cache / (h+".json")
            if not f.exists():
                require(not store.offline, f)
                block = store.get(archive, (lo,hi,lengths[model]))
                f.write_bytes(unpack_member(block,lo,root+member,(lo,hi,h)))
            raw = f.read_bytes()
            require(digest(raw) == h, task)
            doc = strict_json(raw)
            require(int(doc["task_id"]) == task and doc["_split"] == "test", task)
            require(digest(json.dumps(doc["eval"], sort_keys=True, ensure_ascii=False).encode()) == ev, task)
            files.append(dict(task=task,model=model,start=lo,end=hi,target=h,evaluation=ev,revision=revision))
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    export(args.out, inspect(PublicFiles(args.inputs, True), PublicFiles(args.cache,args.offline)))
