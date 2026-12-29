"""Load complete, digest-checked AndroidWorld modules without Android services."""

import contextlib
import hashlib
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
LOCK = "3734daeed42bfd9efede01fc7b4a970da4871f062010a0d99f857221cda606f2"
TASK = "android_world/task_evals/single/calendar/calendar.py"
TESTS = (
    "android_world/task_evals/common_validators/sqlite_validators_test.py",
    "android_world/task_evals/single/calendar/calendar_test.py",
)
ORDER = (
    "env/device_constants",
    "utils/datetime_utils",
    "utils/fuzzy_match_lib",
    "utils/file_utils",
    "task_evals/task_eval",
    "task_evals/utils/sqlite_schema_utils",
    "task_evals/utils/sqlite_utils",
    "task_evals/utils/sqlite_test_utils",
    "task_evals/common_validators/sqlite_validators",
    "task_evals/single/calendar/events_generator",
    "task_evals/single/calendar/calendar_utils",
    "task_evals/single/calendar/calendar_evaluators",
    "task_evals/single/calendar/calendar",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(data, expected, name):
    require(sha(data) == expected, f"SHA-256 mismatch for {name}")
    return data


def pins():
    data = (HERE / "pins.json").read_bytes()
    lock = json.loads(checked(data, LOCK, "pins.json"))
    paths = {"android_world/" + name + ".py" for name in ORDER}
    require(set(lock["sha256"]) == paths.union(TESTS), "Incomplete module list")
    return lock


def fetch(destination):
    """Create a new directory. No checkout or installation step."""
    lock = pins()
    destination.mkdir()
    base = f"https://raw.githubusercontent.com/{lock['repository']}/{lock['revision']}"
    for name, digest in lock["sha256"].items():
        with urlopen(f"{base}/{name}", timeout=30) as response:
            data = checked(response.read(1_000_000), digest, name)
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def read_sources(source):
    return {
        name: checked((source / name).read_bytes(), digest, name)
        for name, digest in pins()["sha256"].items()
    }


def apply_change(inputs):
    """Apply the proposed patch to a private copy and pin the resulting bytes."""
    lock = pins()
    change = checked((HERE / "repeat-limit.patch").read_bytes(),
                     lock["patch_sha256"], "repeat-limit.patch")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        task = root / TASK
        task.parent.mkdir(parents=True)
        task.write_bytes(checked(inputs[TASK], lock["sha256"][TASK], TASK))
        env = {"PATH": os.environ["PATH"], "GIT_CEILING_DIRECTORIES": str(root.parent),
               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "apply", "--whitespace=error", "-"], input=change,
                       cwd=root, env=env, check=True)
        revised = checked(task.read_bytes(), lock["patched_calendar_sha256"], "revised file")
    return {**inputs, TASK: revised}


def _module(name):
    """Create package shells without importing project initializers or plugins."""
    module = types.ModuleType(name)
    module.__package__ = name.rpartition(".")[0]
    module.__path__ = []
    sys.modules[name] = module
    if "." in name:
        parent, _, attr = name.rpartition(".")
        package = sys.modules.get(parent) or _module(parent)
        setattr(package, attr, module)
    return module


@contextlib.contextmanager
def modules(inputs, proposed=False, *, use_absl=False):
    """Load only the named modules. No file transfer or device calls at import."""
    lock = pins()
    expected = dict(lock["sha256"])
    if proposed:
        expected[TASK] = lock["patched_calendar_sha256"]
    require(set(expected) == set(inputs), "Unexpected module set")
    for name, digest in expected.items():
        checked(inputs[name], digest, name)
    for pkg in ("android_env", "android_world"):
        require(pkg not in sys.modules, f"Use a fresh interpreter without {pkg}")
    with patch.dict(sys.modules):
        if not use_absl:
            _module("absl").logging = logging
        _module("android_env.env_interface").AndroidEnvInterface = object
        _module("android_env.components.errors")
        _module("android_env.proto.adb_pb2").AdbResponse = object
        _module("android_world.env.interface").AsyncEnv = object
        _module("android_world.env.adb_utils")
        _module("android_world.env.setup_device.setup")
        _module("android_world.utils.app_snapshot")
        for suffix in ORDER:
            name = "android_world/" + suffix + ".py"
            module = _module(name[:-3].replace("/", "."))
            module.__file__ = name
            del module.__path__
            exec(compile(inputs[name], name, "exec", dont_inherit=True), module.__dict__)
        yield module
