"""Recover two score fields from the authors' pinned release. Never unpack an archive."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip
import json
import os
import re
import subprocess
import tarfile
import tempfile
import threading
import time

REVISION = "4cd87da65623ce92a9bfe5de5f38a2f8b88837d7"
DATASET = "WebArena-Pro/neurips_2026_traces_generic_agent"
ROOT = "https://huggingface.co/datasets/" + DATASET + "/resolve/" + REVISION + "/"
ANCHOR = "2de2bb7bfb68c3679d22ce4e46ccb6c3e5781640f97e192f6c67946a774bdfc8"
EARLY = "episode/summary_info.json"
LATEST = "outcome/summary_info.json"
MAX_RANGE = 3_000_000


def require(condition, context):
    if not condition:
        raise ValueError(str(context))


def digest(data):
    return sha256(data).hexdigest()


def strict_json(raw):
    def pairs(items):
        obj = dict(items)
        require(len(obj) == len(items), "duplicate JSON key")
        return obj
    return json.loads(raw, object_pairs_hook=pairs)


def path_ok(name):
    return (re.fullmatch(r"[a-zA-Z0-9/_.-]+", name) and
            not set(name.split("/")).intersection({"", ".", ".."}))


class PublicFiles:
    """HTTPS only. Do not log transient storage locations or redirects."""

    def __init__(self, cache, offline):
        self.cache = Path(cache)
        self.offline = offline
        self.lock = threading.Lock()
        self.next = 0.0
        self.stop = threading.Event()

    def get(self, name, span=None, *, episode=False):
        require(path_ok(name), name)
        limit = 10_000_000 if name.endswith(".gz") else 2_000_000
        opts = []
        if span is not None:
            lo, hi, total = span
            limit = hi - lo + 1
            require(0 <= lo <= hi < total and limit <= (48_000_000 if episode else MAX_RANGE), "unsafe range")
            opts = ["--range", f"{lo}-{hi}"]
        require(name.endswith(".tar") == bool(span), "never request a whole archive")
        for attempt in range(4):
            with self.lock:
                delay = max(0, self.next - time.monotonic())
                self.next = time.monotonic() + delay + .35
            if self.stop.wait(delay):
                raise RuntimeError("stopped after an access or integrity error")
            with tempfile.TemporaryDirectory() as temp:
                headers = Path(temp) / "headers"
                cmd = ["curl", "-q", "--silent", "--location", "--max-redirs", "5",
                       "--proto", "=https", "--proto-redir", "=https", "--max-time",
                       "120" if episode else "45", "--max-filesize", str(max(limit, 65536)), "-D", str(headers)]
                proc = subprocess.run(cmd + opts + [ROOT + name], capture_output=True)
                h = headers.read_bytes().decode("latin1") if headers.exists() else ""
            body = proc.stdout
            codes = re.findall(r"^HTTP/[\d.]+ (\d{3})", h, re.M)
            code = int(codes[-1]) if codes else 0
            bound = re.findall(r"^content-range:\s*bytes (\d+)-(\d+)/(\d+)", h, re.I | re.M)
            ok = proc.returncode == 0 and code == (206 if span else 200) and 0 < len(body) <= limit
            if span:
                ok = bool(ok and bound and tuple(map(int, bound[-1])) == span and len(body) == limit)
            entry = [datetime.now(timezone.utc).isoformat(), name, span, code, proc.returncode,
                     len(body), digest(body), ok]
            with self.lock:
                with (self.cache / "requests.jsonl").open("a") as stream:
                    print(json.dumps(entry), file=stream)
            if ok:
                return body
            if code in (401, 403, 404) or (span and code == 200) or proc.returncode == 63:
                break
            if code == 429:
                wait = re.findall(r"^retry-after:\s*(\d+)", h, re.I | re.M)
                with self.lock:
                    self.next = max(self.next, time.monotonic() + (int(wait[-1]) if wait else 305))
            elif attempt < 3:
                time.sleep(3 ** attempt)
        self.stop.set()
        raise OSError("unverified transfer", name, span, code, proc.returncode)

    def fetch(self, name, expected):
        require(path_ok(name), name)
        path = self.cache / name
        if not path.exists():
            require(not self.offline, "missing " + name)
            data = self.get(name)
            require(digest(data) == expected, "download hash " + name)
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        data = path.read_bytes()
        require(digest(data) == expected, "local hash " + name)
        return data


def catalog(store):
    hashes = store.fetch("SHA256SUMS", ANCHOR)
    sums = {n: h for h, n in (s.split() for s in hashes.decode().splitlines() if s)}
    manifest = strict_json(store.fetch("manifest.json", sums["manifest.json"]))
    records = {}
    lengths = {}
    for item in manifest["archives"]:
        model, index = item["model"], item["index"]
        require(item["sha256"] == sums[item["path"]] and item["index_sha256"] == sums[index], model)
        require(item["path"] == f"archives/test/{model}.tar" and model not in lengths, model)
        lengths[model] = item["archive_bytes"]
        keys = set()
        correct = 0
        for number, line in enumerate(store.fetch(index, sums[index]).splitlines(), 1):
            row = strict_json(line)
            task = row["task_id"]
            require(type(task) is int and task not in keys, (model, task))
            keys.add(task)
            root = f"test/{model}/task-{task:03d}/"
            require(row["valid"] is True and row["model"] == model and row["archive"] == item["path"], root)
            require(row["episode_dir"] == root + "episode" and row["original_summary"] == root + EARLY, root)
            require(row["summary"] == root + LATEST and row["task_info"] == root + "outcome/task_info.json", root)
            require(row["final_step"] == root + f"episode/step_{row['n_steps']}.pkl.gz", root)
            require(row["success"] is (row["reward"] == 1), root)
            correct += row["success"]
            records[root] = (row, number, {})
        require(keys == set(manifest["unique_task_ids"]) and len(keys) == item["runs"] == 300, model)
        require(item["successes"] == correct, model)
    require(len(records) == manifest["total_runs"] == 2700 and len(lengths) == 9, "archive count")
    offsets = defaultdict(int)
    raw = store.fetch("file_inventory.jsonl.gz", sums["file_inventory.jsonl.gz"])
    for i, line in enumerate(gzip.GzipFile(fileobj=BytesIO(raw)), 1):
        record = json.loads(line)
        model, path = record["model"], record["path"]
        root = "/".join(path.split("/")[:3]) + "/"
        name = path[len(root):]
        row, _, parts = records[root]
        require(model == row["model"] and name not in parts, path)
        pos = offsets[model]
        size = record["size"]
        parts[name] = (pos, pos+1536+size-1, record["sha256"])
        offsets[model] += 1536 + 512*((size+511)//512)
    require(i == manifest["source_files"] == 210043, "inventory length")
    for model, offset in offsets.items():
        require(((offset + 1024 + 10239)//10240)*10240 == lengths[model], model)
    for root, (row, _, parts) in records.items():
        for member, key in [(EARLY, "trajectory_summary_sha256"), (LATEST, "summary_sha256"),
                            ("episode/exp_args.pkl", "exp_args_sha256"),
                            (row["final_step"][len(root):], "final_step_sha256")]:
            require(parts[member][2] == row[key], root + member)
        receipts = [k for k in parts if re.fullmatch(r"provenance/correction-\d+/receipt.json", k)]
        require(len(receipts) == row["correction_layers"] and
                bool(receipts) == (parts[EARLY][2] != parts[LATEST][2]), root)
    return records, lengths


def unpack_member(payload, offset, wanted, expected):
    """Read a single PAX and file header in memory. No filesystem extraction."""
    lo, hi, pin = expected
    start = lo-offset
    block = payload[start:hi-offset+1]
    require(len(block) == hi-lo+1 and start >= 0, wanted)
    with tarfile.open(fileobj=BytesIO(block), mode="r:") as tf:
        info = tf.next()
        require(info and info.isfile() and info.name == wanted and
                info.offset_data == 1536 and info.size == len(block)-1536, wanted)
    content = block[1536:]
    require(digest(content) == pin, "member " + wanted)
    return content


def recover(store, root, entry, total):
    row, _, parts = entry
    members = [EARLY, LATEST]
    if row["correction_layers"]:
        members += ["outcome/task_info.json", "selection.json"]
        for i in range(1, row["correction_layers"]+1):
            prefix = "provenance/correction-%d/" % i
            members.extend(prefix + p for p in ("corrected-summary.json", "receipt.json"))
    folder = store.cache / "json" / root
    found = {}
    pending = []
    for k in members:
        path = folder / k
        if not path.exists():
            require(not store.offline, "missing " + root + k)
            pending.append(k)
        else:
            content = path.read_bytes()
            require(digest(content) == parts[k][2], "damaged " + root + k)
            found[k] = content
    cap = MAX_RANGE if row["correction_layers"] else 32768
    while pending:
        lo = min(parts[k][0] for k in pending)
        block = [k for k in pending if parts[k][1]-lo+1 <= cap]
        require(block, "oversize " + root)
        hi = max(parts[k][1] for k in block)
        response = store.get(row["archive"], (lo, hi, total))
        for k in block:
            content = unpack_member(response, lo, root+k, parts[k])
            path = folder / k
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(content)
            found[k] = content
            pending.remove(k)
    return {k: strict_json(raw) for k, raw in found.items()}


def collect(store, subset="all"):
    records, lengths = catalog(store)
    targets = sorted(records, key=lambda k: (-records[k][0]["correction_layers"], k))
    if subset == "changes":
        targets = [k for k in targets if records[k][0]["correction_layers"]]
    if subset == "sample":
        targets = targets[:2] + targets[-1:]
    def fetch(root):
        row = records[root][0]
        docs = recover(store, root, records[root], lengths[row["model"]])
        require(docs[LATEST]["cum_reward"] == row["reward"], root)
        require(docs[EARLY]["n_steps"] == docs[LATEST]["n_steps"] == row["n_steps"], root)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i, _ in enumerate(pool.map(fetch, targets), 1):
            if i % 50 == 0 or i == len(targets):
                print(f"{i}/{len(targets)} pairs checked", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--subset", choices=["all", "changes", "sample"], default="all")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    collect(PublicFiles(args.cache, args.offline), args.subset)
