"""Verify pinned outputs, regression tests and an optional Kotlin expansion."""

import argparse
import csv
import io
import logging
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pinned
import replay
from fixtures import COLUMNS, expected_times
from pinned import checked, require

RESULTS = {
    "scores.csv": "211a50734fc05c84015b552c94315448898d84f34dc2c6159c014e2ff94ea106",
    "stored.csv": "a5e4a5d65b0f7b1a9320ee59d219f2d518cdb1a292537c5b57e23a7bc25f2dd4",
    "rows.jsonl": "652da17d5b6fffe4a55ba599ff32a64803de8f5342348000ae6b6c601e05f642",
}
KOTLIN = "2b6e1c7e7ec14cffdfd258f2f3bbe7b328a8fe8efcdcf2d022bbde292a43470d"
REGRESSION = "408bfa369cc139c6d10cc6fc3d9a34e5de01b52ddeacd462ac92f9f4ce3da47b"
CHANGES = {"count_two", "until_tomorrow", "until_late", "weekly_count_two", "weekly_until_late"}
UNRESOLVED = {"all_days", "stale_mask"}


def data_rows(data):
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    by_id = {row["case_id"]: row for row in rows}
    require(len(by_id) == len(rows), "Repeated case ID")
    return by_id


def check_scores(outputs):
    require(outputs.keys() == RESULTS.keys(), "Wrong set of output files")
    for name, digest in RESULTS.items():
        checked(outputs[name], digest, name)
    scores = data_rows(outputs["scores.csv"])
    for case_id, row in scores.items():
        _, name = case_id.split("/")
        expected, original, proposed = (int(row[k]) for k in ("expected", "original", "proposed"))
        if name in CHANGES:
            require((expected, original, proposed) == (0, 1, 0), case_id)
        elif name in UNRESOLVED:
            require((expected, original, proposed) == (1, 0, 0), case_id)
        else:
            require(expected == original == proposed, case_id)
    require(len(scores) == 44, "Missing scores")
    return scores


def check_native(outputs, native):
    """Bind every expansion to the exact SQL values. No comparison by name alone."""
    controls = data_rows(checked(native, KOTLIN, "controls.csv"))
    stored = data_rows(outputs["stored.csv"])
    scores = data_rows(outputs["scores.csv"])
    require(len(stored) == 24 and stored.keys() == controls.keys(), "Mismatched cases")
    late_bounds = []
    for case_id, row in stored.items():
        app = controls[case_id]
        for key in COLUMNS:
            require(row[key] == app[key], f"{case_id} differs in {key}")
        day, name = case_id.split("/")
        starts = [int(t) for t in app["starts_utc"].split()]
        ends = [int(t) for t in app["ends_utc"].split()]
        actual = list(zip(starts, ends, strict=True))
        require(len(actual) == int(app["occurrence_count"]), case_id)
        open_ended = int(row["repeat_limit"]) == 0
        require(int(app["open_ended"]) == int(open_ended), case_id)
        same_window = actual == expected_times(day, scores[case_id]["target"])
        valid = open_ended and same_window
        require(int(valid) == int(scores[case_id]["expected"]), case_id)
        if name in {"until_late", "weekly_until_late"}:
            require(same_window and not open_ended, f"Invalid late control {case_id}")
            late_bounds.append(case_id)
    require(len(late_bounds) == 4, "Missing late-end cases")


def check_regression(sources):
    """Expect four failing subtests before the change and none after it."""
    name = "upstream_repeat_limit_test.py"
    code = checked((HERE / name).read_bytes(), REGRESSION, name)
    keys = {(method, interval) for method in ("test_count_limit", "test_end_date")
            for interval in (86400, 604800)}
    for proposed in (False, True):
        inputs = pinned.apply_change(sources) if proposed else sources
        with pinned.modules(inputs, proposed):
            module = types.ModuleType("upstream_repeat_limit_test")
            exec(compile(code, name, "exec", dont_inherit=True), module.__dict__)
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            result = unittest.TestResult()
            suite.run(result)
            require(result.testsRun == 6 and not result.errors and not result.skipped,
                    f"Incomplete unit tests: {result.errors}")
            failures = {(test.test_case._testMethodName, test.params["interval"])
                        for test, _ in result.failures}
            require(failures == (set() if proposed else keys),
                    f"Unexpected regression results: {result.failures}")


def must_reject(call, message):
    try:
        call()
    except ValueError as exc:
        require(message in str(exc), f"Unexpected error: {exc}")
    else:
        raise ValueError("Altered input accepted")


def check_integrity(sources, outputs, native):
    # Appending a harmless comment preserves logic but breaks the byte binding.
    altered = {**sources, pinned.TASK: sources[pinned.TASK] + b"\n# changed\n"}
    must_reject(lambda: list(replay.paired(altered)), "SHA-256 mismatch")
    must_reject(lambda: pinned.apply_change(altered), "SHA-256 mismatch")
    def altered_result():
        revised = pinned.apply_change(sources)
        revised[pinned.TASK] += b"\n# changed\n"
        with pinned.modules(revised, proposed=True):
            pass
    must_reject(altered_result, "SHA-256 mismatch")

    with tempfile.TemporaryDirectory() as tmp, patch.object(pinned, "HERE", Path(tmp)):
        for name in ("pins.json", "repeat-limit.patch"):
            path = Path(tmp) / name
            data = (HERE / name).read_bytes()
            path.write_bytes(data + b"\n")
            must_reject(lambda: pinned.apply_change(sources), "SHA-256 mismatch")
            path.write_bytes(data)
    for name in RESULTS:
        changed = {**outputs, name: outputs[name] + b"\n"}
        must_reject(lambda: check_scores(changed), "SHA-256 mismatch")
    if native is not None:
        must_reject(lambda: check_native(outputs, native + b"\n"), "SHA-256 mismatch")
        # An unchanged case ID cannot hide a mismatched interval.
        changed = {**outputs, "stored.csv": outputs["stored.csv"].replace(b",86400,", b",86401,", 1)}
        must_reject(lambda: check_native(changed, native), "differs in repeat_interval")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=HERE / "reference")
    parser.add_argument("--native", type=Path, help="sibling Kotlin controls.csv")
    args = parser.parse_args()
    logging.disable(logging.WARNING)
    sources = pinned.read_sources(args.sources)
    outputs = replay.artifacts(sources)
    check_scores(outputs)
    replay.check_files(args.reference, outputs)
    check_regression(sources)
    print("44 pairs match. Only the 10 finite-series decisions changed.")
    print("6 unit tests. Four failing subtests before, none after.")
    native = args.native.read_bytes() if args.native else None
    if native is not None:
        check_native(outputs, native)
        print("24 Kotlin schedule checks match the stored inputs and expected decisions.")
        print("Four finite schedules match every requested time inside the window.")
    else:
        print("Kotlin cross-check omitted. Supply --native to include it.")
    check_integrity(sources, outputs, native)
    print("Altered inputs and results were rejected.")


if __name__ == "__main__":
    main()
