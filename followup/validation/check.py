"""Replay the May decision check with Python 3.9+. No archives or remote code."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
REVIEW = "webarenapro/agent_trajectory_reviews/resolve/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671/"
GENERIC = "WebArena-Pro/neurips_2026_traces_generic_agent/resolve/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/"
REVIEW_HASH = "e9a2a11cb0d48dd60c01d09eccf52c5bbcac5f44a9790e168296d50f0af31fa1"
GENERIC_HASH = "2de2bb7bfb68c3679d22ce4e46ccb6c3e5781640f97e192f6c67946a774bdfc8"
PLAN = {"protocol.md": "4b44e103af62414eabe032a27f1e4963b2fbcb8f2f6490de549719e65c5ebdf0",
        "amendment.md": "66deeeceece163b9a197060a53d0e2a884c8540e1c90a5c753b682c1ae6ef4bb"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked(data, fingerprint):
    require(hashlib.sha256(data).hexdigest() == fingerprint, "input digest mismatch")
    return data


def fetch(name, fingerprint):
    body = subprocess.check_output([
        "curl", "-qfsSL", "--proto", "=https", "--proto-redir", "=https",
        "--max-filesize", "2000000", "--max-time", "45", "--retry", "2",
        "https://huggingface.co/datasets/" + name])
    return checked(body, fingerprint)


@dataclass(frozen=True)
class Run:
    task: str
    uid: str
    name: str
    model: str
    computed: bool
    human: bool
    reviewers: frozenset


def parse(r):
    a, b = r["computed_outcome"], r["human_outcome"]
    require({a, b} <= {"solved", "unsolved"}, "unexpected outcome")
    require(r["outcome_validation"] == ("agree" if a == b else "disagree"), "agreement flag")
    name, task = r["run_dir_name"], r["task_id"]
    require(r["run_id"].split("/")[-1] == name and re.fullmatch("[0-9]{20}", task)
            and name.endswith("_on_webarena-pro." + task + "_0"), "task / run mismatch")
    return Run(task, r["run_id"], name, r["agent_model"], a == "solved", b == "solved",
               frozenset([r["reviewer"]]))


def collapse(rows, *, amended=False):
    seen = {}
    for r in rows:
        prior = seen.get(r.uid)
        if prior is not None:
            require(amended, "original stop: repeated run ID")
            require(replace(prior, reviewers=r.reviewers) == r, "conflicting run metadata or grades")
            require(prior.reviewers.isdisjoint(r.reviewers), "repeated reviewer and run")
            r = replace(r, reviewers=prior.reviewers | r.reviewers)
        seen[r.uid] = r
    require(len({r.name for r in seen.values()}) == len(seen), "nonunique directory")
    return list(seen.values())


def tasks(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row.task].append(row)
    return groups


def matrix(comparisons, unit="tasks"):
    cells = Counter(comparisons)
    return dict({unit: sum(cells.values())}, both=cells[True, True], neither=cells[False, False],
                computed_only=cells[True, False], human_only=cells[False, True])


def decision(groups, k):
    return matrix((sum(r.computed for r in v) >= k, sum(r.human for r in v) >= k)
                  for v in groups.values() if len(v) >= k)


def pair_summary(groups):
    n = Counter(tasks=0, pairs=0, repeated=0, both_pass=0, human_rejection=0,
                all_pairs=0, some_pairs=0, no_pairs=0)
    probability = Fraction()
    for group in groups.values():
        pairs = list(combinations((r for r in group if r.computed), 2))
        if not pairs:
            continue
        repeats = sum(a.uid == b.uid for a, b in pairs)
        both = sum(a.uid != b.uid and a.human and b.human for a, b in pairs)
        n.update(tasks=1, pairs=len(pairs), repeated=repeats, both_pass=both,
                 human_rejection=len(pairs)-repeats-both, all_pairs=both == len(pairs),
                 some_pairs=0 < both < len(pairs), no_pairs=not both)
        probability += Fraction(both, len(pairs))
    return dict(n, task_then_pair=str(probability / n["tasks"]) if n["tasks"] else None)


def histogram(values):
    return {str(k): v for k, v in sorted(Counter(values).items())}


def profiles(groups):
    # One aggregate row per distinct combination of four counts. No identifiers.
    stats = Counter()
    for group in groups.values():
        counts = Counter((r.computed, r.human) for r in group)
        stats[tuple(counts[a, b] for a in (True, False) for b in (True, False))] += 1
    return [dict(tasks=n, both=a, computed_only=b, human_only=c, neither=d)
            for (a, b, c, d), n in sorted(stats.items())]


def expand(table):
    groups = {}
    for profile in table:
        for _ in range(profile["tasks"]):
            task = str(len(groups))
            group = groups[task] = []
            for field, a, b in (("both", True, True), ("computed_only", True, False),
                                ("human_only", False, True), ("neither", False, False)):
                for _ in range(profile[field]):
                    group.append(Run(task, str(len(group)), "", "", a, b, frozenset()))
    return groups


def primary(groups):
    return dict(runs=matrix(((r.computed, r.human) for v in groups.values() for r in v), "runs"),
                coverage=histogram(map(len, groups.values())),
                thresholds={str(k): decision(groups, k) for k in (1, 2, 3)},
                exactly_two=decision({k: v for k, v in groups.items()
                                      if sum(r.computed for r in v) == 2}, 2),
                pairs=pair_summary(groups))


def metadata(doc, rows):
    sel = doc["selection"]
    require(len(rows) == doc["review_entry_count"] == 300 and
            len(tasks(rows)) == doc["unique_task_id_count"] == 169, "coverage")
    require({k: len(v) for k, v in tasks(rows).items() if len(v) > 1} ==
            doc["duplicate_task_ids"], "review multiplicity")
    models = set(r.model for r in rows)
    reviewers = Counter(alias for r in rows for alias in r.reviewers)
    require(reviewers == sel["kept_by_reviewer"] and len(reviewers) ==
            sel["anonymization"]["reviewer_alias_count"], "reviewer counts")
    require(models == sel["kept_by_model_outcome"].keys() ==
            sel["raw_by_model_outcome"].keys(), "model roster")
    removed = Counter()
    for model in models:
        kept = Counter("solved" if r.human else "unsolved" for r in rows if r.model == model)
        raw = Counter(sel["raw_by_model_outcome"][model])
        require(kept == sel["kept_by_model_outcome"][model] and
                sum(kept.values()) == sel["per_agent_model_limit"] and
                all(raw[k] >= n for k, n in kept.items()), "selection counts")
        removed.update(raw - kept)
    require(sum(removed.values()) == sel["removed_over_model_limit_count"] ==
            doc["source_review_entry_count"] - len(rows) and
            sel["removed_exact_duplicate_reviewer_run_count"] == 0, "selection")
    return dict(models=len(models), reviewer_counts=sorted(reviewers.values()),
                omitted_by_human_grade=dict(removed), cap=sel["per_agent_model_limit"],
                source_reviews=doc["source_review_entry_count"])


def overlap(runs):
    sums = fetch(GENERIC + "SHA256SUMS", GENERIC_HASH)
    files = [line.split() for line in sums.decode().splitlines() if "  metadata/" in line]
    require(len(files) == len({p for _, p in files}) == 9, "model index count")
    names, ids = [], set()
    for sha, path in files:
        require(re.fullmatch(r"metadata/[a-z0-9.-]+\.jsonl", path), "unexpected index")
        index = [json.loads(line) for line in fetch(GENERIC + path, sha).splitlines()]
        panel = {r["task_id"] for r in index}
        require(len(panel) == len(index) == 300 and (not ids or ids == panel), "panel")
        ids = panel
        names.extend(r["source_trajectory_summary"].split("/")[-2] for r in index)
    def dates(items):
        return histogram(date.fromisoformat(name[:10]).isoformat()[:7] for name in items)
    return dict(index_rows=len(names), distinct_index_names=len(set(names)),
                later_months=dates(names), review_months=dates(r.name for r in runs),
                matching_names=len({r.name for r in runs}.intersection(names)),
                matching_literal_ids=len({r.task for r in runs}.intersection(map(str, ids))))


def diagnostics(rows, runs):
    groups, raw = tasks(runs), tasks(rows)
    panels = [v for v in groups.values() if len(v) >= 2]
    def different(v):
        return any(len(a.reviewers | b.reviewers) > 1 for a, b in combinations(v, 2))
    def comparison(field):
        def select(g):
            return {k for k, v in g.items() if sum(getattr(r, field) for r in v) >= 2}
        ids = select(groups)
        models = {k for k, v in groups.items() if len({r.model for r in v if getattr(r, field)}) >= 2}
        return dict(review_rows=len(select(raw)), runs=len(ids), distinct_models=len(models),
                    changed_by_rows=len(select(raw) ^ ids), changed_by_models=len(models ^ ids))
    return dict(
        reviews=matrix(((r.computed, r.human) for r in rows), "reviews"),
        reviews_per_run=histogram(len(r.reviewers) for r in runs),
        coverage_by_rows=histogram(map(len, raw.values())),
        review_pairs=pair_summary(raw),
        same_model_run_pairs=sum(a.model == b.model for v in panels for a, b in combinations(v, 2)),
        same_model_tasks=sum(len({r.model for r in v}) != len(v) for v in panels),
        units={field: comparison(field) for field in ("computed", "human")},
        multiple_reviewers_possible=sum(map(different, panels)),
        different_reviewers=matrix((different(r for r in v if r.computed),
                                    different(r for r in v if r.human)) for v in panels),
        omit_model=[decision(tasks(r for r in runs if r.model != model), 2)
                    for model in sorted({r.model for r in rows})],
        omit_reviewer=sorted([decision(tasks(collapse([r for r in rows if alias not in r.reviewers],
                                                     amended=True)), 2)
                              for alias in {a for r in rows for a in r.reviewers}], key=lambda m: m["tasks"]))


def online():
    doc = json.loads(fetch(REVIEW + "traces_reviews.json", REVIEW_HASH))
    rows = [parse(r) for r in doc["records"]]
    selection = metadata(doc, rows)
    try:
        collapse(rows)
    except ValueError as error:
        require(str(error) == "original stop: repeated run ID", "unexpected stop")
    else:
        raise ValueError("original stop did not reproduce")
    runs = collapse(rows, amended=True)
    groups = tasks(runs)
    return dict(selection=selection, profiles=profiles(groups), primary=primary(groups),
                sensitivity=diagnostics(rows, runs), later=overlap(runs))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    require(args.online or not args.write, "write requires --online")
    for name, sha in PLAN.items():
        checked((HERE / name).read_bytes(), sha)
    path = HERE / "results.json"
    result = online() if args.online else json.loads(path.read_bytes())
    reconstructed = expand(result["profiles"])
    require(profiles(reconstructed) == result["profiles"] and
            primary(reconstructed) == result["primary"], "profile replay")
    if args.write:
        path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    require(json.loads(path.read_bytes()) == result, "result drift")
    print("Online full replay OK" if args.online else "Offline primary replay OK")
    print(result["primary"]["thresholds"]["2"], result["primary"]["pairs"])


if __name__ == "__main__":
    main()
