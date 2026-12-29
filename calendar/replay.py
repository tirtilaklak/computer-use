"""Exercise the original and proposed task on identical temporary SQLite rows."""

import argparse
from contextlib import closing, contextmanager
import csv
from dataclasses import asdict, fields, replace
import io
import json
import logging
from pathlib import Path
import random
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fixtures import (COLUMNS, DATES, DAY, DESCRIPTION, DURATION, TITLE, WEEK,
                      cases, instant)
from pinned import apply_change, fetch, modules, pins, read_sources, require, sha


class LocalTransfer:
    """The only controller method provided. The DB retains its upstream basename."""

    def __init__(self, path):
        self.path = path
        self.reads = 0

    @contextmanager
    def pull_file(self, remote, timeout_sec=None):
        require(remote == "/data/data/com.simplemobiletools.calendar.pro/databases/events.db",
                "Unexpected request for a device file")
        require(timeout_sec is None and self.path.is_file(), "Invalid local transfer")
        self.reads += 1
        yield str(self.path.parent)


def request(calendar, day, target):
    """Fix only the base event, frequency draw and number of random distractors."""
    Task = calendar.SimpleCalendarAddRepeatingEvent
    start = instant(day, 9)
    base = calendar.sqlite_schema_utils.CalendarEvent(
        start_ts=start, end_ts=start + DURATION, title=TITLE, description=DESCRIPTION)
    with (patch.object(Task, "_get_random_target_row", return_value=base),
          patch.object(random, "choice", return_value=target),
          patch.object(random, "randint", return_value=0)):
        params = Task.generate_random_params()
    task = Task(params)
    ref, = params["row_objects"]
    interval, bit = (DAY, 0) if target == "daily" else (WEEK, 1 if day.endswith("16") else 64)
    require(ref == replace(base, repeat_interval=interval, repeat_rule=bit),
            "Unexpected generated reference")
    require(params["repeat_rule"] == target and ref.repeat_limit == 0,
            "Requested an unbounded series")
    require(f"recurs {target}, forever" in task.goal and "30 minutes" in task.goal
            and f"{day} at 9h" in task.goal, "Unexpected generated goal")
    return task, ref


def rows(Event, day, case):
    """Construct the submitted rows separately from the generated reference."""
    start = instant(day, 9)
    event = Event(id=42, title=TITLE, description=DESCRIPTION, source="simple-calendar",
                  start_ts=start, end_ts=start + case.duration,
                  repeat_interval=case.interval, repeat_rule=case.rule,
                  repeat_limit=case.limit)
    background = Event(id=7, title="Library pickup", source="simple-calendar",
                       description="Bring card.",
                       start_ts=start - DAY, end_ts=start - DAY + 900,
                       repeat_interval=DAY, repeat_limit=-3)
    before = [] if case.background == "none" else [background]
    after = [replace(event, id=42+i) for i in range(case.copies)]
    if case.background == "keep":
        after.insert(0, background)
    elif case.background == "edit":
        after.insert(0, replace(background, repeat_limit=-4))
    return before, after


def store(path, schema, state):
    with closing(sqlite3.connect(path)) as db, db:
        columns = {col[1] for col in db.execute("PRAGMA table_info(events)")}
        require(columns == {f.name for f in fields(schema.CalendarEvent)},
                "Unexpected events schema, missing columns could silently use defaults")
        db.execute("DELETE FROM events")
        for event in state:
            db.execute(*schema.insert_into_db(event, "events"))


def readback(path):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM events ORDER BY id")]


def observe(calendar):
    from android_world.task_evals.utils import sqlite_test_utils

    schema = calendar.sqlite_schema_utils
    with tempfile.TemporaryDirectory() as tmp, patch.object(tempfile, "tempdir", tmp):
        db = Path(sqlite_test_utils.setup_test_db())
        for day in DATES:
            for case in cases(day):
                key = f"{day}/{case.name}"
                task, ref = request(calendar, day, case.target)
                before, after = rows(schema.CalendarEvent, day, case)
                env = SimpleNamespace(controller=LocalTransfer(db))
                store(db, schema, before)
                task.before = task.list_rows(env)
                require(task.before == before, f"Starting rows disagree for {key}")
                store(db, schema, after)
                actual = readback(db)
                require(actual == [asdict(r) for r in after], f"Readback mismatch for {key}")
                score = task.is_successful(env)
                require(type(score) is float and score in (0.0, 1.0), "Unexpected score")
                require(env.controller.reads == 2, "Missing before/after read")
                require(task.before == before, "Unexpected baseline mutation")
                require(readback(db) == actual, "Unexpected database mutation")
                yield dict(case_id=key, target=case.target, expected=int(case.expected),
                           native_control=case.native, goal_sha256=sha(task.goal.encode()),
                           reference=asdict(ref), before=[asdict(r) for r in before],
                           after=actual), int(score)


def as_csv(columns, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def paired(inputs):
    with modules(inputs) as original:
        baseline = list(observe(original))
    with modules(apply_change(inputs), proposed=True) as revised:
        treatment = list(observe(revised))
    seen = set()
    for (untreated, score), (treated, new_score) in zip(baseline, treatment, strict=True):
        key = untreated["case_id"]
        require(key not in seen and untreated == treated, f"Unpaired input for {key}")
        seen.add(key)
        yield dict(**untreated, original=score, proposed=new_score)


def artifacts(inputs):
    records = list(paired(inputs))
    require(len(records) == 44, "Expected 44 controls")
    columns = ("case_id", "target", "expected", "original", "proposed")
    scores = [{col: record[col] for col in columns} for record in records]
    stored = []
    for record in records:
        if record["native_control"]:
            row, = record["after"]
            require(row["id"] == 42 and row["time_zone"] == "UTC"
                    and row["source"] == "simple-calendar" and row["type"] == 0
                    and row["repetition_exceptions"] == "[]" and row["flags"] == 0,
                    "Invalid application input")
            stored.append({"case_id": record["case_id"], **{k: row[k] for k in COLUMNS}})
    require(len(stored) == 24, "Expected 24 schedule controls")
    return {
        "scores.csv": as_csv(columns, scores),
        "stored.csv": as_csv(("case_id", *COLUMNS), stored),
        "rows.jsonl": "".join(json.dumps(r, sort_keys=True) + "\n" for r in records).encode(),
    }


def check_files(directory, outputs):
    for name, data in outputs.items():
        require((directory / name).read_bytes() == data, f"Reproduction differs for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fetch", type=Path, metavar="NEW_DIR", help="retrieve pinned files")
    source.add_argument("--sources", type=Path, help="use pinned local files, offline")
    parser.add_argument("--out", type=Path, help="write fresh outputs in a new directory")
    parser.add_argument("--check", type=Path, help="require byte equality to existing outputs")
    args = parser.parse_args()
    logging.disable(logging.WARNING)  # Expected failures otherwise log the reference row.
    if args.fetch:
        fetch(args.fetch)
    outputs = artifacts(read_sources(args.fetch or args.sources))
    if args.check:
        check_files(args.check, outputs)
    if args.out:
        args.out.mkdir()
        for name, data in outputs.items():
            (args.out / name).write_bytes(data)
    print("AndroidWorld", pins()["revision"])
    print("44 paired cases, 24 stored schedule controls")
    for name, data in outputs.items():
        print(sha(data), name)


if __name__ == "__main__":
    main()
