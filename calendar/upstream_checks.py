"""Optional upstream tests. Requires absl-py 2.1.0 in addition to Python 3.11."""

import argparse
from importlib.metadata import version
import logging
from pathlib import Path
import random
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pinned import TESTS, apply_change, modules, read_sources, require


def forbidden(*args, **kwargs):
    raise RuntimeError("Unexpected device or snapshot call")


def check(inputs, proposed):
    random.seed(951774)
    with (tempfile.TemporaryDirectory() as tmp, patch.object(tempfile, "tempdir", tmp),
          modules(inputs, proposed, use_absl=True)):
        from android_world.task_evals.task_eval import TaskEval
        from android_world.env import adb_utils
        from android_world.utils import app_snapshot

        # The original tests patch these two names in their setup.
        adb_utils.issue_generic_request = forbidden
        app_snapshot.restore_snapshot = forbidden
        suite = unittest.TestSuite()
        for path in TESTS:
            module = types.ModuleType(Path(path).stem)
            exec(compile(inputs[path], path, "exec", dont_inherit=True), module.__dict__)
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        # These tests call initialize_task, which otherwise tries to set a phone clock.
        with patch.object(TaskEval, "initialize_device_time", autospec=True):
            result = unittest.TextTestRunner(verbosity=2).run(suite)
        require(result.wasSuccessful() and result.testsRun == 29 and not result.skipped,
                "Unexpected upstream test result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    args = parser.parse_args()
    require(version("absl-py") == "2.1.0", "Requires absl-py 2.1.0")
    logging.disable(logging.WARNING)
    inputs = read_sources(args.sources)
    print("Original checker", flush=True)
    check(inputs, False)
    print("Proposed change", flush=True)
    check(apply_change(inputs), True)


if __name__ == "__main__":
    main()
