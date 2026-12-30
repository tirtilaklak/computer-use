"""Read only checksum-pinned public metadata. Never download archives or print task rows."""
from collections import Counter, defaultdict
import gzip
from itertools import combinations
import json
import subprocess

from check import PRO, OMNI, VARIANTS, require, selective, verify

source = verify.source
signature = verify.derive.signature
RELEASES = {
    "traces_codex_gpt-6.2_astra_high": (
        "fe1c9f27ca6bd5e44dda6c74593a04df0fbf43e0",
        "24664c9a9948886cfb87ab716ac2cb5365e1cdda44e2093151c5f8a65d419664"),
    "traces_codex_gpt-6.2_sol_high": (
        "3782609b34fa78c954e54e0829f34c8b293b77fa",
        "1d6ae2793272b7319d8fe2156877dfd79e831b674299fe7091413f5b41f170d0"),
    "traces_gemini_cli_gemini-4-neon_high": (
        "e9d98c85b69a64dd8f897fa007eea423b4e7728b",
        "a8a4e3539ef80fe3b62f9d045f5f88da1e3c5562cf0d25ce3cc99cdf96a0db2e"),
    "traces_gemini_cli_gemini-4-carbon_high": (
        "4b119c23c7157bc1eed2e9e1ceee426a6959d4c3",
        "ce2c386159ffc85b5a3cbf8b17fb79033bde7d531f2746394001bd984a0f76be"),
}


class Indexes:
    def __init__(self, repo, revision):
        self.url = f"https://huggingface.co/datasets/{repo}/resolve/{revision}/"

    def fetch(self, name, expected):
        require(source.path_ok(name) and (name in ("SHA256SUMS", "manifest.json")
                or name.endswith((".jsonl.gz", ".jsonl"))), "unexpected file")
        body = subprocess.check_output([
            "curl", "-qfsSL", "--proto", "=https", "--proto-redir", "=https",
            "--retry", "2", "--max-time", "60", "--max-filesize", "15000000", self.url + name])
        require(source.digest(body) == expected, "checksum mismatch in " + name)
        return body


def original(tasks):
    verify.release()
    records, _ = source.catalog(Indexes(source.DATASET, source.REVISION))
    steps = defaultdict(dict)
    for item, line, parts in records.values():
        task, label = item["task_id"], item["model"]
        row = tasks[task][label]
        fingerprint = signature([(item["trajectory_summary_sha256"], item["final_step_sha256"])])
        inventory = signature([(name, end - start + 1 - 1536, sha)
                               for name, (start, end, sha) in parts.items() if name.startswith("episode/")])
        require(row["pair"] == fingerprint and row["episode"] == inventory, "record identity drift")
        require(int(row["line"]) == line and (row["selected_band"] == "full") == (item["reward"] == 1),
                "score or line drift")
        steps[task][label] = item["n_steps"]
    stats = Counter()
    for task, rows in tasks.items():
        passing = {name for name, row in rows.items() if row["selected_band"] == "full"}
        equal = steps[task][PRO] == steps[task][OMNI]
        same = rows[PRO]["episode"] == rows[OMNI]["episode"]
        truth = len({rows[name]["episode"] for name in passing}) >= 2
        stats["equal_steps"] += equal
        stats["equal_steps_distinct"] += equal and not same
        stats["unequal_steps_shared"] += not equal and same
        stats["step_rule_errors"] += selective(passing, lambda: equal) != truth
        stats["equal_steps_distinct_at_boundary"] += equal and not same and passing == VARIANTS
    return stats


def later(repo, revision, anchor, task_ids):
    store = Indexes("WebArena-Pro/" + repo, revision)
    sums = {name: sha for sha, name in (s.split() for s in store.fetch("SHA256SUMS", anchor).decode().splitlines())}
    manifest = json.loads(store.fetch("manifest.json", sums["manifest.json"]))
    require(manifest["repo_id"] == "WebArena-Pro/" + repo and manifest["split"] == "test", "release")
    index = "metadata/selected.jsonl"
    by_dir = {}
    for line in store.fetch(index, sums[index]).splitlines():
        row = source.strict_json(line)
        root = row["trial_dir"]
        require(root == f"selected/task-{int(row['task_id']):03d}/trial" and root not in by_dir, "trial index")
        require(row["selected"] is True and row["valid_grade"] is True and
                row["success"] == int(row["reward"] == 1) and type(row["steps"]) is int, "invalid grade")
        by_dir[root] = row
    require(len(by_dir) == len(task_ids) == 300, "panel size")
    files = defaultdict(dict)
    for part in manifest["archives"]:
        name = part["inventory"]
        lines = gzip.decompress(store.fetch(name, sums[name])).splitlines()
        require(len(lines) == part["files"], "inventory length")
        for line in lines:
            item = json.loads(line)
            path = item["path"]
            root = "/".join(path.split("/")[:3])
            if root.endswith(("/task", "/outcome")):
                require(root.rsplit("/", 1)[0] + "/trial" in by_dir, "unexpected extra member")
                continue
            require(by_dir[root]["archive"] == part["archive"] and path not in files[root], "file index")
            files[root][path] = (item["size"], item["sha256"])

    rows = {}
    for root, row in by_dir.items():
        members = files[root]
        for name in ("core_result", "native_result"):
            require(members[row[name]][1] == row[name + "_sha256"], "result mismatch")
        inventory = signature([(p[len(root)+1:], size, sha) for p, (size, sha) in members.items()])
        trajectory = members[root + "/agent/trajectory.json"][1]
        rows[int(row["task_id"])] = dict(full=row["reward"] == 1, steps=row["steps"],
                                         inventory=inventory, trajectory=trajectory)
    successes = sum(r["full"] for r in rows.values())
    require(rows.keys() == task_ids and successes == manifest["summary"]["successes"], "panel mismatch")
    return rows, dict(successes=successes, files=sum(map(len, files.values())))


def compare_later(panel, task_ids):
    counts = Counter()
    for task in task_ids:
        rows = [release[task] for release in panel]
        passing = [row for row in rows if row["full"]]
        eligible = len({r["inventory"] for r in passing}) >= 2
        counts["tasks"] += 1
        counts["eligible"] += eligible
        counts["label_errors"] += (len(passing) >= 2) != eligible
        counts["exactly_two"] += len(passing) == 2
        by_steps = len({r["steps"] for r in passing}) >= 2
        counts["step_merge_errors"] += by_steps != eligible
        counts["step_errors_at_two"] += len(passing) == 2 and by_steps != eligible
        for a, b in combinations(rows, 2):
            counts["pairs"] += 1
            counts["shared_inventories"] += a["inventory"] == b["inventory"]
            counts["matching_trajectories"] += a["trajectory"] == b["trajectory"]
            counts["equal_steps"] += a["steps"] == b["steps"]
            counts["equal_steps_both_full"] += a["steps"] == b["steps"] and a["full"] and b["full"]
    return counts


def controls(task_ids):
    details, panel = {}, []
    for repo, (revision, anchor) in RELEASES.items():
        rows, details[repo] = later(repo, revision, anchor, task_ids)
        panel.append(rows)
    return dict(releases=details, all_four=compare_later(panel, task_ids),
                codex=compare_later(panel[:2], task_ids), gemini_cli=compare_later(panel[2:], task_ids))


def verify_sources(tasks, expected):
    require(original(tasks) == expected["original_steps"], "step comparison changed")
    require(controls(tasks.keys()) == expected["controls"], "control results changed")
