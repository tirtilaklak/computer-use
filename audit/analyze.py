"""Recompute the tables from derived comparisons, with no network access."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
from pathlib import Path
import re

from derive import export
from source import require, digest

DEVELOPMENT = {1,24,41,44,73,169,185}
EXPOSED = DEVELOPMENT | {86,94,95,159,161,162,163,167,176}
PRO = "gemini-3.1-pro-preview"
OMNI = PRO + "-omni"
FIELDS = """task model line domain method pair episode corrections folders episode_band
            interim_band selected_band move episode_rank selected_rank""".split()
KEYS = ["episode_labels", "episode_unique", "published_labels", "published_unique"]
PUBLIC = Path(__file__).resolve().parents[1] / "data"


def read_rows(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == FIELDS, "unexpected columns")
        rows = list(reader)
    require(len(rows) == 2700, "row count")
    for r in rows:
        require(len(r) == len(FIELDS) and all(r.values()), "empty or extra field")
        for key in ("line", "task", "move", "episode_rank", "selected_rank"):
            r[key] = int(r[key])
        require(r["move"] in {-1,0,1}, r["task"])
        for key in ("episode_band","selected_band","interim_band"):
            require(r[key] in {"zero", "partial", "full"}, r["task"])
        for key in ("episode", "pair"):
            require(re.fullmatch(r"[0-9a-f]{64}", r[key]), r["task"])
        if r["corrections"] == "none":
            require(r["move"] == 0, "change without correction")
        if r["move"] == 0:
            require(r["episode_band"] == r["selected_band"], "unexplained movement")
    models = {r["model"] for r in rows}
    tasks = {r["task"] for r in rows}
    require(len(models) == 9 and len(tasks) == 300, "panel")
    require(len({(r["model"], r["task"]) for r in rows}) == 2700, "repeated key")
    for model, group in group_by(rows, "model").items():
        require({r["line"] for r in group} == set(range(1,301)), model)
    for task, block in group_by(rows,"task").items():
        require(len({r["domain"] for r in block}) == 1, task)
        for stage in ("episode", "selected"):
            vals = {r[stage+"_rank"] for r in block}
            require(vals == set(range(1,len(vals)+1)), task)
    for key, other in [("pair","episode"), ("episode","pair")]:
        for group in group_by(rows, key).values():
            require(len({(r[other], r["task"], r["episode_rank"], r["selected_rank"],
                          r["episode_band"], r["selected_band"]) for r in group}) == 1, "conflict")
    return rows


def group_by(rows, field):
    result = defaultdict(list)
    for row in rows:
        result[row[field]].append(row)
    return result


def counts(rows):
    return [len({r[key] for r in rows if r[score] == "full"})
            for score in ("episode_band","selected_band") for key in ("model","episode")]


def coverage(rows):
    return [dict(task=t, domain=block[0]["domain"], **dict(zip(KEYS,counts(block))))
            for t,block in sorted(group_by(rows, "task").items())]


def screen(tasks, minimum):
    groups = [{r["task"] for r in tasks if r[key] >= minimum} for key in KEYS]
    before, after = groups[0], groups[-1]
    return dict(minimum=minimum, **dict(zip(KEYS, map(len, groups))),
                common=len(before & after), only_episode_labels=len(before-after),
                only_published_unique=len(after-before), changed=len(before ^ after),
                net=len(after)-len(before), leave=sorted(before-after), enter=sorted(after-before))


def change(a,b):
    if a == b:
        return "same_tie" if not a else "same_order"
    return "new_order" if not a else ("new_tie" if not b else "reversal")


def preferences(rows, skip_same=False):
    tally = Counter()
    reversals = set()
    for group in group_by(rows, "task").values():
        for a,b in combinations(group, 2):
            if skip_same and a["episode"] == b["episode"]:
                continue
            for name, suffix in (("credit","_rank"), ("pass","_band")):
                def better(stage):
                    def value(row):
                        z = row[stage + suffix]
                        return z if suffix == "_rank" else int(z == "full")
                    return (value(a) > value(b)) - (value(a) < value(b))
                move = change(better("episode"), better("selected"))
                tally[name+"_"+move] += 1
                if move == "reversal":
                    reversals.add(a["task"])
    return dict(**{key:tally[key] for key in (name+"_"+tag for name in ["pass","credit"]
                for tag in ["same_tie","same_order","new_order","new_tie","reversal"])},
                reversal_tasks=sorted(reversals))


def stats(rows):
    changed = [r for r in rows if (r["episode_band"] == "full") != (r["selected_band"] == "full")]
    result = dict(rows=len(rows), unique=len({r["episode"] for r in rows}),
                  tasks=len({r["task"] for r in rows}),
                  early=sum(r["episode_band"] == "full" for r in rows),
                  published=sum(r["selected_band"] == "full" for r in rows),
                  up=sum(r["move"] == 1 for r in rows),
                  down=sum(r["move"] == -1 for r in rows),
                  added=sum(r["selected_band"] == "full" for r in changed),
                  removed=sum(r["episode_band"] == "full" for r in changed),
                  changed_tasks=len({r["task"] for r in changed}),
                  new_from_zero=sum(r["episode_band"] == "zero" for r in changed),
                  new_from_partial=sum(r["episode_band"] == "partial" for r in changed))
    return result


def sample_summary(rows):
    tasks = coverage(rows)
    return dict(**stats(rows), any=screen(tasks,1), two=screen(tasks,2))


def once(rows):
    seen = set()
    for r in rows:
        if r["episode"] not in seen:
            seen.add(r["episode"])
            yield r


def report(rows):
    tasks = coverage(rows)
    single = list(once(rows))
    def omit(**filters):
        return [r for r in rows if all(r[k] not in v for k,v in filters.items())]
    samples = {"all":rows, "distinct":single,
               "without_pro":omit(model={PRO}), "without_omni":omit(model={OMNI}),
               "without_repair": [r for r in rows if "judge_" not in r["corrections"]],
               "without_development_rows": [r for r in rows if r["task"] not in DEVELOPMENT or
                   (r["task"] == 169 and r["model"] not in {"qwen3.5-9b","qwen3.8-27b"}) or
                   (r["task"] in {1,41,44} and r["model"] != "claude-opus-4.7") or
                   (r["task"] in {73,185} and r["model"] != "gemma-4-26b-a4b-it") or
                   (r["task"] == 24 and r["model"] != "gemini-3.1-flash-lite-preview")],
               "without_development_tasks":omit(task=DEVELOPMENT),
               "without_prior_tasks":omit(task=EXPOSED)}
    for key in sorted({r["domain"] for r in rows}):
        samples["without_domain_"+key] = omit(domain={key})
    study = {"screen":[screen(tasks,k) for k in range(1,10)],
             "sensitivity":{key:sample_summary(subset) for key,subset in samples.items()},
             "comparisons":{"labels":preferences(rows), "skip_same_pair":preferences(rows,True),
                            "one_per_episode":preferences(single)},
             "movement":dict(Counter(r["episode_band"]+"_"+r["selected_band"] for r in rows)),
             "model":{k:stats(v) for k,v in group_by(rows,"model").items()},
             "method":{k:stats(v) for k,v in group_by(rows,"method").items()},
             "history":{k:stats(v) for k,v in group_by(rows,"corrections").items()},
             "duplicates":dict(Counter(str(len(v)) for v in group_by(rows,"episode").values()))}
    return tasks, study


def save(rows, dest):
    dest.mkdir(parents=True,exist_ok=True)
    tasks, study = report(rows)
    export(dest/"tasks.csv",tasks)
    (dest/"results.json").write_bytes((json.dumps(study, indent=2, sort_keys=True)+"\n").encode())
    export(dest/"thresholds.csv",[{k:v for k,v in r.items() if k not in ("leave","enter")}
                                  for r in study["screen"]])
    return study


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    result = save(read_rows(args.input),args.out)
    print(json.dumps(result["screen"][:2],indent=2))
