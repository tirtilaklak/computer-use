"""Audit public labeling timestamps and paired grades. Never emit individual records."""
from collections import defaultdict
import csv
from datetime import datetime
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
from urllib.request import urlopen

WEB = "https://huggingface.co/datasets/webarenapro/agent_trajectory_reviews/resolve/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671/traces_reviews.json"
ARB = "https://huggingface.co/datasets/McGill-NLP/agent-reward-bench/resolve/b6d17e646009d6cb63d5dd7be78807b680693f61/data/annotations.csv"


def fetch(url, pin):
    with urlopen(url, timeout=30) as response:
        data = response.read()
    if sha256(data).hexdigest() != pin:
        raise ValueError("Archive changed")
    return data.decode()


def audit():
    arb = csv.DictReader(StringIO(fetch(ARB, "155be0e6530d190c14a056f0195aaafa081c2a45a36e8f72b922c9fdc6838367")))
    if set(arb.fieldnames) != {"annotator_name", "benchmark", "task_id", "model_name", "exp_name",
                              "trajectory_success", "trajectory_side_effect",
                              "trajectory_optimality", "trajectory_looping"}:
        raise ValueError("Review annotation schema")
    n = sum(1 for _ in arb)
    data = json.loads(fetch(WEB, "e9a2a11cb0d48dd60c01d09eccf52c5bbcac5f44a9790e168296d50f0af31fa1"))
    rows = data["records"]
    events, groups = defaultdict(list), defaultdict(dict)
    for r in rows:
        if set(r) != {"agent_model", "computed_outcome", "human_outcome", "outcome_validation",
                      "review_file", "review_file_relative", "review_key", "reviewed_at",
                      "reviewer", "run_dir_name", "run_id", "task_id"}:
            raise ValueError("WebArena review schema")
        t = datetime.fromisoformat(r["reviewed_at"])
        if t.utcoffset() is None:
            raise ValueError("No timezone")
        events[r["reviewer"]].append((t, r["task_id"], r["run_id"], r["human_outcome"]))
        table = groups[r["task_id"]]
        checks = table.setdefault(r["run_id"], [])
        checks.append((r["reviewer"], r["human_outcome"]))
        if len(set(label for _, label in checks)) != 1:
            raise ValueError("Disputed label")
    consecutive = []
    for group in events.values():
        group.sort()
        consecutive.extend(zip(group, group[1:]))
    gaps = [(b[0] - a[0]).total_seconds() for a, b in consecutive]
    same = [(a, b) for a, b in consecutive if a[1] == b[1] and a[2] != b[2]]
    solved = {a[1] for a, b in same if a[3] == b[3] == "solved"}
    any_pair, shared, separate = set(), set(), set()
    for task, table in groups.items():
        good = [{i for i, label in checks if label == "solved"} for checks in table.values()]
        for left, right in combinations((reviewers for reviewers in good if reviewers), 2):
            any_pair.add(task)
            if left & right:
                shared.add(task)
            if len(left | right) > 1:
                separate.add(task)
    if not solved <= shared:
        raise ValueError("Sequence mismatch")
    return {
        "AgentRewardBench": {
            "annotation_rows_all_splits": n,
            "review_duration_field": False,
            "review_timestamp_field": False,
        },
        "WebArena-Pro": {
            "review_rows_before_selection": data["source_review_entry_count"],
            "retained": len(rows),
            "review_duration_field": False,
            "review_timestamp_fields": ["reviewed_at"],
            "reviewer_aliases": len(events),
            "adjacent_events_same_alias": len(gaps),
            "gaps_above_5_minutes": sum(t > 300 for t in gaps),
            "gaps_above_60_minutes": sum(t > 3600 for t in gaps),
            "same_task_distinct_run_adjacent_events": len(same),
            "tasks_with_two_solved_run_ids": len(any_pair),
            "tasks_with_pair_same_alias": len(shared),
            "tasks_with_pair_different_aliases": len(separate),
            "tasks_with_pair_both_options": len(shared & separate),
            "tasks_with_adjacent_solved_pair_same_alias": len(solved),
        },
        "valid_pairs_per_hour": None,
    }


if __name__ == "__main__":
    result = audit()
    path = Path(__file__).with_name("timing.json")
    if path.exists() and json.loads(path.read_text()) != result:
        raise ValueError("Unexpected result")
    print(json.dumps(result, indent=2))
