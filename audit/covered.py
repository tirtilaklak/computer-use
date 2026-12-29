"""Print the complete list of covered tasks, retaining every model alias."""
import argparse
import csv
from pathlib import Path
import io
import sys
from analyze import PUBLIC, read_rows, group_by
from source import require


def csv_bytes():
    records = group_by(read_rows(PUBLIC / "observations.csv"), "task")
    with (PUBLIC / "tasks.csv").open(encoding="utf-8", newline="") as f:
        tasks = {int(r["task"]): r for r in csv.DictReader(f)}
    require(set(records) == set(tasks), "Task mismatch")
    text = io.StringIO(newline="")
    out = csv.writer(text, lineterminator="\n")
    out.writerow(["task", "domain", "episode_unique", "published_unique",
                  "published_labels", "newly_covered", "models_by_episode"])
    count = 0
    for task in sorted(records):
        block = records[task]
        groups = group_by(block, "episode")
        examples = []
        for group in groups.values():
            require(len({r["selected_band"] for r in group}) == 1, "Mixed verdicts")
            if group[0]["selected_band"] == "full":
                examples.append(" + ".join(sorted(r["model"] for r in group)))
        row = tasks[task]
        require(len(examples) == int(row["published_unique"]), task)
        if examples:
            count += 1
            out.writerow([task, row["domain"], row["episode_unique"], len(examples),
                          row["published_labels"], int(row["episode_unique"] == "0"),
                          " | ".join(sorted(examples))])
    require(count == 154, "Coverage")
    return text.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        require((PUBLIC / "covered.csv").read_bytes() == csv_bytes(), "List has changed")
        print("Verified 154 covered tasks, including model aliases.")
    else:
        sys.stdout.buffer.write(csv_bytes())
