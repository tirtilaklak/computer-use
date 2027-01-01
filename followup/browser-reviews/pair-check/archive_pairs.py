"""Read the posted six-agent Online-Mind2Web labels and check every observed key."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REV = "1a8db93168d5d7870402b7f453160e1c557153c8"
BASE = (
    "https://raw.githubusercontent.com/OSU-NLP-Group/Online-Mind2Web/"
    + REV
    + "/data/evaluation_results/online_mind2web_evaluation_results/"
)
CHECK = "737873bfee9c7fb78e84bd22c8dc7695905451e5b311677b3b5d0fd3599dc05f"
NAMES = (
    "SeeAct",
    "Agent-E",
    "Browser_Use",
    "Claude_Computer_Use_3.5",
    "Claude_Computer_Use_3.7",
    "Operator",
)
FILES = tuple(k.lower().replace("-", "") + "_results.json" for k in NAMES)
JUDGES = ("webjudge_o4-mini", "webjudge_gpt4o")


def need(value, explanation):
    if not value:
        raise ValueError(explanation)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    raw = (HERE / "sources.json").read_bytes().replace(b"\r\n", b"\n")
    need(sha(raw) == CHECK, "Unexpected file manifest")
    files = json.loads(raw)
    need(
        len(files) == 13
        and {f for f, _, _ in files}
        == {"human_label.json"} | {j + "/" + k for j in JUDGES for k in FILES},
        "Wrong archive files",
    )
    return files


def load(cache=None):
    def one(entry):
        name, size, expected = entry
        if cache is None:
            with urlopen(BASE + name, timeout=90) as src:
                data = src.read(size + 1)
        else:
            data = (cache / name).read_bytes()
        need(len(data) == size and sha(data) == expected, "Source mismatch " + name)
        if name == "human_label.json":
            return name, json.loads(data)
        # Only the ID, task wording and final verdict are used.
        rows = []
        for line in data.splitlines():
            row = json.loads(line)
            rows.append((row["task_id"], row["confirmed_task"], row["final_eval"]))
        return name, rows

    with ThreadPoolExecutor(4) as executor:
        return dict(executor.map(one, sources()))


def aligned(files):
    human, task = {}, {}
    for row in files["human_label.json"]:
        key = row["task_id"]
        need(
            type(key) is str
            and key
            and key not in task
            and type(row["confirmed_task"]) is str
            and row["confirmed_task"],
            "Invalid task",
        )
        task[key] = row["confirmed_task"]
        labels = [row[name + "_human_label"] for name in NAMES]
        need(set(labels) <= {"0", "1", "2"}, "Unrecognized human label")
        human[key] = tuple(None if v == "2" else int(v) for v in labels)
    need(len(task) == len(set(task.values())) == 300, "Duplicate or missing tasks")
    autos = []
    for j in JUDGES:
        index = {}
        for i, name in enumerate(FILES):
            for key, wording, result in files[j + "/" + name]:
                need(
                    (key, i) not in index and key in task and wording == task[key],
                    "Mismatched task ID or wording, or duplicate grade",
                )
                need(type(result) is int and result in (0, 1), "Unknown machine label")
                index[key, i] = result
        autos.append(index)
    records = []
    for key in sorted(task, key=lambda x: sha(("pair-screen-1/" + x).encode())):
        records.append(
            tuple((human[key][i], autos[0].get((key, i)), autos[1].get((key, i))) for i in range(6))
        )
    return records
