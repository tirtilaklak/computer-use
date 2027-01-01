"""Read the Microsoft CUAVerifierBench public Browserbase split.

Only named columns are decoded. No browser screenshots or interactions are
downloaded. The small annotation file is pinned in full, but reviewer comments
are never decoded. No output includes reviewer or task identifiers.
"""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
REV = "c19eb323cd802add5c3d2840ff13044061364867"
BASE = "https://huggingface.co/datasets/microsoft/CUAVerifierBench/resolve/" + REV + "/"
LABELS = "annotations/fara7b_om2w_browserbase-00000-of-00001.parquet"
LABEL_SHA = "10d459cf76e888de082534be156f60974176617242ce5ebdaac554461468ab84"
LABEL_BYTES = 77932
SLICES_SHA = "46353af0c00e401ba49c34eb53f1a1b5a898a5717c1830072c23018906133691"
HUMAN = [
    "task_id",
    "annotator",
    "human_judgement_outcome",
    "human_judgement_process",
    "human_process_score",
    "informed_outcome_agreement",
]
AGENT = ["task_id", "uv_rubric_score", "uv_outcome_success"]


def need(value, message):
    if not value:
        raise ValueError(message)


def check(data, size, digest):
    need(
        len(data) == size and hashlib.sha256(data).hexdigest() == digest,
        "Source length or digest mismatch",
    )
    return data


def manifest():
    data = (HERE / "slices.json").read_bytes().replace(b"\r\n", b"\n")
    return json.loads(check(data, len(data), SLICES_SHA))


def fetch(url, size, digest, region=None):
    headers = {"Accept-Encoding": "identity"}
    if region:
        lo, hi, total = region
        headers["Range"] = f"bytes={lo}-{hi}"
    with urlopen(Request(url, headers=headers), timeout=60) as s:
        if region:
            need(
                s.status == 206 and s.headers.get("Content-Range") == f"bytes {lo}-{hi}/{total}",
                "Byte range unavailable. No fallback to the full trajectory file.",
            )
        else:
            need(s.status == 200, "Annotation source unavailable")
        return check(s.read(size + 1), size, digest)


def tables():
    """Read only the three requested columns from sparse, temporary Parquet files."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    human = fetch(BASE + LABELS, LABEL_BYTES, LABEL_SHA)
    labels = pq.ParquetFile(io.BytesIO(human)).read(columns=HUMAN)
    tables = []
    for spec in manifest():

        def pull(part):
            start, end, h = part
            return start, fetch(BASE + spec["path"], end - start + 1, h, (start, end, spec["size"]))

        with tempfile.TemporaryFile() as f, ThreadPoolExecutor(4) as pool:
            f.write(b"PAR1")
            for offset, data in pool.map(pull, spec["parts"]):
                f.seek(offset)
                f.write(data)
            need(f.seek(0, 2) == spec["size"], "Unexpected file extent")
            f.seek(0)
            tables.append(pq.ParquetFile(f).read(columns=AGENT))
    return pa.concat_tables(tables), labels


def groups(machine, human):
    """Return anonymous in-memory run records. Use codes only to test overlap."""
    by_task = defaultdict(dict)
    for row in human:
        key, reader, outcome, process, score, later = [row[k] for k in HUMAN]
        need(key and reader and reader not in by_task[key], "Invalid reader assignment")
        need({outcome, process} <= {"Correct", "Incorrect"}, "Unexpected blind rating")
        need(later in ("agree", "disagree", ""), "Unexpected later judgment")
        need(
            type(score) is float and math.isfinite(score) and 0 <= score <= 1,
            "Invalid process score",
        )
        by_task[key][reader] = (outcome == "Correct", process == "Correct", score >= 0.8, later)
    runs = []
    for row in machine:
        key, rubric, success = [row[k] for k in AGENT]
        need(key in by_task and key.count("--") == 1, "Invalid or repeated task")
        need(type(success) is int and success in (0, 1), "Invalid machine result")
        need(type(rubric) is float and 0 <= rubric <= 1, "Invalid machine score")
        panel = by_task.pop(key)
        need(len(panel) >= 2, "Fewer than two reviews")
        site, index = key.split("--")
        need(site and index, "Empty task key component")
        runs.append((site, success, rubric, panel))
    need(not by_task, "Unmatched annotations")
    return runs
