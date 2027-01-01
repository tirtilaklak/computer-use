"""Compare public task definitions across releases. All grades stay with the May runs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check

BASE = {
    "may": "webarenapro/task-intents-and-rubrics/resolve/bcaa25c61b11ad68f74afeddd7eeb74f3c7d4231/",
    "november": "WebArena-Pro/WebArena-Pro/resolve/f3397d2a196aa34b4936772dc52a84fbec75d31a/configs/",
}
GROUPS = ("same_rubrics", "other_rubrics", "unmatched")
RESULT = HERE / "task-overlap.json"

# Fix the label as well as the profile. Pooled counts alone survive a whole-group
# swap. These are local integrity checks. Only the online join tests membership.
LABELED_PINS = {
    "other_rubrics": "54b719df967dee701c131e1413a80422594aa475d4d60364ff01ee19f7924793",
    "same_instruction_and_sites": "967110e495fe4b36342e0b39d0d2a41d71a0e66a076cf5a1c2174814b4ff6ff2",
    "same_rubrics": "03084047c4821d55e3c9e91129d6746bc349841aaabf14b1a091aa7c8a828ca9",
    "unmatched": "67a00bf9861a2f3b9ea389a4f246d295d6ac8ea5b33939046747f74a274de364"
}


def verify_label(name, part):
    payload = json.dumps([name, part], sort_keys=True, separators=(",", ":"), allow_nan=False)
    check.require(hashlib.sha256(payload.encode()).hexdigest() == LABELED_PINS.get(name),
                  "labeled stratum differs from pinned release")


def extract(item, release):
    task, intent, sites = item["task_id"], item["intent"], item["sites"]
    check.require(isinstance(task, str) and task.isdigit(), "invalid task ID")
    check.require(isinstance(intent, str) and intent and isinstance(sites, list) and sites
                  and all(isinstance(s, str) and s for s in sites), "invalid task key")
    rule = item["eval"]
    if release == "may":
        rubrics = tuple(r["text"] for r in rule.get("rubrics", []))
    else:
        check.require(release == "november", "unknown release")
        rubrics = tuple(n["eval_config"]["rubric"] for n in rule["nodes"])
        task = str(int(task))
    check.require(all(isinstance(s, str) and s for s in rubrics), "invalid rubric")
    digest = hashlib.sha256(json.dumps(rule, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return task, (intent, tuple(sites)), rubrics, digest


def index(items, release):
    result, keys = {}, set()
    for item in items:
        task, key, rubrics, digest = extract(item, release)
        check.require(task not in result and key not in keys, "ambiguous task ID or instruction and sites")
        keys.add(key)
        result[task] = key, rubrics, digest
    return result


def load(release, pins):
    def get(name):
        check.require(re.fullmatch(r"[a-z0-9-]+[.]raw[.]json", name), "invalid filename")
        data = json.loads(check.fetch(BASE[release] + name, pins[name]))
        check.require(isinstance(data, list), "invalid file")
        return data
    with ThreadPoolExecutor(4) as pool:
        return index((item for items in pool.map(get, pins) for item in items), release)


def classify(reviewed, may, november):
    newer = {key: (rubrics, digest) for key, rubrics, digest in november.values()}
    check.require(len(newer) == len(november) and set(reviewed) <= may.keys(), "invalid join")
    groups = {label: set() for label in GROUPS}
    same_definition = 0
    for task in reviewed:
        key, words, digest = may[task]
        if key not in newer:
            groups["unmatched"].add(task)
            continue
        other_words, other_digest = newer[key]
        same_definition += digest == other_digest
        label = "same_rubrics" if words and words == other_words else "other_rubrics"
        groups[label].add(task)
    return groups, same_definition


def disjoint(groups):
    """Pair as many automated passes as possible once per task. A spare run may sit out."""
    tasks = candidates = kept = pairs = low = high = 0
    for runs in groups.values():
        n = sum(r.computed for r in runs)
        if n < 2:
            continue
        h = sum(r.computed and r.human for r in runs)
        tasks += 1
        candidates += n
        kept += h
        pairs += n // 2
        # Separate failed runs to lose the most pairs. Pair retained passes together to lose the fewest.
        low += max(0, n // 2 - (n - h))
        high += h // 2
    return dict(tasks=tasks, automated_passes=candidates, retained_passes=kept,
                pairs=pairs, minimum_retained=low, maximum_retained=high)


def summary(groups):
    runs = check.matrix(((r.computed, r.human) for g in groups.values() for r in g), "runs")
    return dict(tasks=len(groups), runs=runs, pair_eligibility=check.decision(groups, 2),
                candidate_pairs=check.pair_summary(groups), disjoint_pairs=disjoint(groups))


def aggregate(rows, runs, ids):
    groups = check.tasks(r for r in runs if r.task in ids)
    check.require(groups.keys() == ids, "missing reviews")
    pairs = [(a, b) for g in groups.values() for a, b in combinations(g, 2)
             if a.computed and b.computed and len(a.reviewers | b.reviewers) > 1]
    return dict(review_rows=sum(r.task in ids for r in rows),
                profiles=check.profiles(groups), summary=summary(groups),
                pairs_with_different_aliases=len(pairs),
                retained_with_different_aliases=sum(a.human and b.human for a, b in pairs))


def online():
    pins = json.loads((HERE / "task-files.json").read_bytes())
    check.require(set(pins) == set(BASE) and pins["may"].keys() == pins["november"].keys()
                  and len(pins["may"]) == 21, "unexpected file inventory")
    may, november = (load(k, pins[k]) for k in ("may", "november"))
    data = HERE.parents[1] / "data"
    test = list(csv.DictReader((data / "tasks.csv").read_text().splitlines()))
    targets = list(csv.DictReader((data / "targets.csv").read_text().splitlines()))
    check.require(len(test) == len(may) == len(november) == 300
                  and {r["task"] for r in test} == november.keys(), "test panel mismatch")
    check.require(len({r["task"] for r in targets}) == 35 and all(
        november[r["task"]][2] == r["evaluation"] for r in targets), "regrade target mismatch")
    archive = json.loads(check.fetch(check.REVIEW + "traces_reviews.json", check.REVIEW_HASH))
    rows = [check.parse(r) for r in archive["records"]]
    check.metadata(archive, rows)
    runs = check.collapse(rows, amended=True)
    groups, same = classify(check.tasks(runs), may, november)
    groups["same_instruction_and_sites"] = groups["same_rubrics"] | groups["other_rubrics"]
    return dict(may_tasks=len(may), november_test_tasks=len(november),
                reviewed_may_tasks=len(check.tasks(runs)), matching_eval_objects=same,
                matched_regrade_targets=len({r["task"] for r in targets}),
                all_disjoint_pairs=disjoint(check.tasks(runs)),
                strata={k: aggregate(rows, runs, ids) for k, ids in groups.items()})


def verify(result):
    previous = json.loads((HERE / "results.json").read_bytes())
    check.require(result["may_tasks"] == result["november_test_tasks"] == 300
                  and result["reviewed_may_tasks"] == 169 and result["matched_regrade_targets"] == 35
                  and result["matching_eval_objects"] == 0, "panel discrepancy")
    strata = result["strata"]
    check.require(set(strata) == set(GROUPS) | {"same_instruction_and_sites"}, "strata")
    for part in strata.values():
        profiles = part["profiles"]
        for row in profiles:
            check.require(all(type(v) is int and v >= 0 for v in row.values())
                          and row["tasks"] > 0 and sum(row.values()) > row["tasks"], "invalid profile")
        groups = check.expand(profiles)
        check.require(check.profiles(groups) == profiles and summary(groups) == part["summary"],
                      "aggregate replay failed")
        check.require(part["review_rows"] >= part["summary"]["runs"]["runs"], "reviews below runs")
        results = part["summary"]["candidate_pairs"]
        keep, any_pair = part["retained_with_different_aliases"], part["pairs_with_different_aliases"]
        check.require(0 <= keep <= results["both_pass"] and keep <= any_pair <= results["pairs"]
                      and any_pair - keep <= results["human_rejection"], "alias bounds")
    def pooled(names):
        return check.profiles(check.expand([p for n in names for p in strata[n]["profiles"]]))
    check.require(pooled(GROUPS) == previous["profiles"]
                  and sum(strata[k]["review_rows"] for k in GROUPS) == 300, "archive totals")
    check.require(result["all_disjoint_pairs"] == disjoint(check.expand(previous["profiles"])),
                  "disjoint pair total mismatch")
    matched = strata["same_instruction_and_sites"]
    check.require(pooled(GROUPS[:2]) == matched["profiles"], "overlap totals")
    for field in ("review_rows", "pairs_with_different_aliases", "retained_with_different_aliases"):
        check.require(sum(strata[g][field] for g in GROUPS[:2]) == matched[field], "subset mismatch")
    for name, part in strata.items():
        verify_label(name, part)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    check.require(args.online or not args.write, "writing requires --online")
    result = online() if args.online else json.loads(RESULT.read_bytes())
    verify(result)
    if args.write:
        RESULT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    check.require(json.loads(RESULT.read_bytes()) == result, "source or result drift")
    print("All eligible tasks without reusing a run:", result["all_disjoint_pairs"])
    for k, v in result["strata"].items():
        s = v["summary"]
        pairs = s["candidate_pairs"]
        print(k, s["tasks"], "tasks,", s["runs"]["runs"], "May runs,",
              pairs["both_pass"], "retained pairs of", pairs["pairs"])


if __name__ == "__main__":
    main()
