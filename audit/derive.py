"""Transform verified public members into comparison data. Do not publish raw records."""
from collections import defaultdict
from datetime import datetime
import argparse
import csv
import json
import math
from pathlib import Path

from source import EARLY, LATEST, PublicFiles, catalog, digest, recover, require

OFFLINE = "offline_v060"
REPAIRS = {"judge_retry", "judge_transport_repair"}


def signature(items):
    canonical = json.dumps(sorted(items), ensure_ascii=True, separators=(",", ":"))
    return digest(canonical.encode("ascii"))


def grade(v):
    require(type(v) in (float, int) and math.isfinite(v) and 0 <= v <= 1, v)
    return v


def band(value):
    return "full" if value == 1 else ("zero" if value == 0 else "partial")


def sign(before, after):
    return (after > before) - (after < before)


def verify_events(root, row, files, docs):
    """Reconstruct from content links, never the folder number."""
    n = row["correction_layers"]
    if not n:
        return []
    require(docs["selection.json"] == row, (root, "selection"))
    require(grade(docs["outcome/task_info.json"]["score"]) == row["reward"], root)
    edges = {}
    for i in range(1, n+1):
        prefix = f"provenance/correction-{i}/"
        target = prefix + "corrected-summary.json"
        receipt = prefix + "receipt.json"
        rec, summary = docs[receipt], docs[target]
        prov = summary["repair_provenance"]
        kind = prov["kind"]
        src, end = prov["original_sha256"], files[target][2]
        require(src not in edges and src != end, (root, "nonlinear history"))
        require(rec["status"] == "finished" and rec["original_files_unchanged"] is True, root)
        require(rec.get("task_id", row["task_id"]) == row["task_id"], root)
        require(summary["n_steps"] == row["n_steps"], root)
        require(kind in REPAIRS | {OFFLINE}, kind)
        if kind == OFFLINE:
            before, after = rec["original_score"], rec["score"]
            require(rec["corrected_summary_sha256"] == end, root)
            require(rec["corrected_task_info_sha256"] == files[prefix+"corrected-task-info.json"][2], root)
            require(rec["original_summary"] == prov["original_summary"], root)
            require(rec["source_hashes"][rec["original_summary"]] == src, root)
            require(row["source_selection"]["original_summary_sha256"] == src, root)
            require(rec["dry_run"] is False, root)
        elif kind == "judge_retry":
            before, after = rec["old_reward"], rec["reward"]
        else:
            before, after = rec["original_reward"], rec["corrected_reward"]
        require(grade(summary["cum_reward"]) == grade(after), root)
        finished = datetime.fromisoformat(rec.get("finished_at") or rec["at"])
        started = datetime.fromisoformat(rec["started_at"]) if "started_at" in rec else finished
        require(started <= finished, root)
        edges[src] = (end, i, kind, grade(before), grade(after), started, finished)
    pin = files[EARLY][2]
    last = grade(docs[EARLY]["cum_reward"])
    time = None
    events = []
    for _ in range(n):
        next_pin, folder, kind, old, new, start, finish = edges.pop(pin)
        require(last == old and (time is None or time <= start), (root, "continuity"))
        events.append((folder, kind, old, new))
        last, time, pin = new, finish, next_pin
    require(not edges and pin == files[LATEST][2] and last == row["reward"], root)
    require(files["outcome/task_info.json"][2] ==
            files["provenance/correction-%s/corrected-task-info.json" % events[-1][0]][2], root)
    return events


def table(store, partial=False):
    records, lengths = catalog(store)
    rows = []
    for root, record in sorted(records.items()):
        entry, number, parts = record
        model, task = entry["model"], entry["task_id"]
        if partial and not entry["correction_layers"]:
            continue
        docs = recover(store, root, record, lengths[model])
        a, b = (grade(docs[k]["cum_reward"]) for k in (EARLY, LATEST))
        require(b == entry["reward"] and (b == 1) == entry["success"], root)
        require(docs[EARLY]["n_steps"] == docs[LATEST]["n_steps"] == entry["n_steps"], root)
        events = verify_events(root, entry, parts, docs)
        pair = signature([(entry["trajectory_summary_sha256"], entry["final_step_sha256"])])
        episode = signature([(name, hi-lo+1-1536, pin) for name, (lo, hi, pin) in parts.items()
                             if name.startswith("episode/")])
        kinds = [kind for _, kind, _, _ in events]
        require((OFFLINE in kinds) == (entry["method"] == "offline_v060_regrade"), root)
        middle = next((old for _, k, old, _ in events if k == OFFLINE), b)
        rows.append(dict(model=model, task=task, line=number, method=entry["method"],
                         domain=entry["source_selection"]["domain"],
                         steps=entry["n_steps"], pair=pair, episode=episode,
                         corrections=">".join(kinds) or "none", old=a, adjusted=middle, new=b,
                         folders=">".join(str(e[0]) for e in events) or "-"))
    return rows


def transform(rows):
    """Return derived categorical movements and within-task dense ranks, with ties."""
    blocks = defaultdict(list)
    for r in rows:
        blocks[r["task"]].append(r)
    for task, block in sorted(blocks.items()):
        require(len(block) == 9, task)
        ranks = {key: sorted(set(row[key] for row in block)) for key in ("old", "new")}
        for r in sorted(block, key=lambda x: x["model"]):
            result = {k: r[k] for k in ("task", "model", "line", "domain", "method", "pair", "episode",
                                        "corrections", "folders")}
            result.update(episode_band=band(r["old"]), interim_band=band(r["adjusted"]),
                          selected_band=band(r["new"]), move=sign(r["old"], r["new"]),
                          episode_rank=ranks["old"].index(r["old"])+1,
                          selected_rank=ranks["new"].index(r["new"])+1)
            yield result


def export(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--checks-only", action="store_true", help="verify the nonidentical pairs only")
    args = parser.parse_args()
    raw = table(PublicFiles(args.cache, True), args.checks_only)
    print("Validated", len(raw), "score pairs.")
    if not args.checks_only:
        export(args.output, list(transform(raw)))
        print("SHA-256", digest(args.output.read_bytes()))
