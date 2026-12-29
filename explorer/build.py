"""Build a self-contained browser review from a compact, offline task catalog."""
import csv
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REVISION = "4cd87da65623ce92a9bfe5de5f38a2f8b88837d7"
BASE = "https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent"
CATALOG = HERE / "tasks.json"
ROWS = HERE.parent / "data" / "observations.csv"
BANDS = {"full": "F", "partial": "P", "zero": "Z"}
MODELS = {
    "qwen3.5-9b": "Qwen 3.5 9B",
    "qwen3.6-27b": "Qwen 3.6 27B",
    "qwen3.8-27b": "Qwen 3.8 27B",
    "gemma-4-26b-a4b-it": "Gemma 4 26B",
    "gemma-4-31b-it": "Gemma 4 31B",
    "gemini-3.1-flash-lite-preview": "Gemini 3.1 Flash Lite",
    "gemini-3.1-pro-preview": "Gemini 3.1 Pro",
    "gemini-3.1-pro-preview-omni": "Gemini 3.1 Pro Omni",
    "claude-opus-4.7": "Claude Opus 4.7",
}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def compile_tasks(rows_path=ROWS):
    """Read the public observations in any order. Letters follow MODELS within each task."""
    groups = {}
    episode_keys = {}
    with rows_path.open(encoding="utf-8-sig", newline="") as source:
        records = csv.DictReader(source)
        fields = {"task", "model", "line", "episode", "episode_band", "selected_band"}
        header = records.fieldnames or []
        require(fields <= set(header) and len(header) == len(set(header)), "Invalid CSV fields")
        for row in records:
            require(None not in row and all(row[k] for k in fields), "Malformed observation")
            task, model = int(row["task"]), row["model"]
            group = groups.setdefault(task, {})
            require(model in MODELS and model not in group, "Unexpected or repeated task and model")
            digest = row["episode"]
            require(re.fullmatch("[0-9a-f]{64}", digest), "Incomplete episode fingerprint")
            old, new = row["episode_band"], row["selected_band"]
            require(old in BANDS and new in BANDS, "Unknown credit band")
            expected = (task, old, new)
            require(episode_keys.setdefault(digest, expected) == expected,
                    "Records with matching fingerprints disagree")
            group[model] = (int(row["line"]), digest, BANDS[old], BANDS[new])
    require(len(groups) == 300 and len(episode_keys) == 2489, "Unexpected collection size")

    tasks = []
    for task, group in sorted(groups.items()):
        require(group.keys() == MODELS.keys(), "Missing task and model")
        lines = {values[0] for values in group.values()}
        require(len(lines) == 1, "Source line numbers differ by model")
        letters = {}
        records = beside = published = ""
        for model in MODELS:
            _, digest, old, new = group[model]
            records += letters.setdefault(digest, chr(65 + len(letters)))
            beside += old
            published += new
        tasks.append(dict(id=task, line=lines.pop(), records=records,
                          beside=beside, published=published))
    validate(tasks)
    return tasks


def validate(tasks):
    require(len(tasks) == 300, "Expected 300 tasks")
    require([t["line"] for t in tasks] == list(range(1, 301)), "Source line order changed")
    ids = [t["id"] for t in tasks]
    require(ids == sorted(set(ids)) and min(ids) > 0 and max(ids) < 1000, "Invalid task IDs")
    for task in tasks:
        require(set(task) == {"id", "line", "records", "beside", "published"}, "Unexpected field")
        require(type(task["id"]) is int and type(task["line"]) is int, "Invalid numeric identifiers")
        records = task["records"]
        require(re.fullmatch("[A-I]{9}", records), "Invalid record key")
        for name in ("beside", "published"):
            bands = task[name]
            require(re.fullmatch("[ZPF]{9}", bands), "Invalid credit band")
            require(len(set(zip(records, bands))) == len(set(records)), "Matching records disagree")
    require(sum(len(set(t["records"])) for t in tasks) == 2489, "Unexpected record count")


def render(tasks):
    validate(tasks)
    catalog = dict(models=[dict(full=k, short=v) for k, v in MODELS.items()], tasks=tasks)
    values = {
        "STYLE": (HERE / "style.css").read_text(encoding="utf-8"),
        "LOGIC": (HERE / "logic.js").read_text(encoding="utf-8"),
        "APP": (HERE / "app.js").read_text(encoding="utf-8"),
        "DATA": json.dumps(catalog, separators=(",", ":")).replace("<", "\\u003c"),
        "DATASET": BASE,
        "REVISION": REVISION,
        "VERSION": REVISION[:8],
    }
    template = (HERE / "template.html").read_text(encoding="utf-8")
    return re.sub(r"@@([A-Z]+)@@", lambda m: values[m[1]], template)


def compact(tasks):
    body = ",\n".join("  " + json.dumps(t, separators=(",", ":")) for t in tasks)
    return "[\n" + body + "\n]\n"


def main():
    tasks = compile_tasks()
    output = HERE / "Start.html"
    html = render(tasks)
    CATALOG.write_bytes(compact(tasks).encode("utf-8"))
    output.write_bytes(html.encode("utf-8"))
    print(f"{output.name} · {len(tasks)} tasks · {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
