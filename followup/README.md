# Which WebArena-Pro tasks have two distinct successful episodes?

Suppose you need two recordings of a flight search. Task **064** has eight full-credit model labels and seven recordings. For **090**, a design task, the difference matters more. Compare the [two Gemini entries in the file log](../data/witness.csv#L2-L3). Each holds 95 files totaling 41,093,261 bytes. The [original byte check](../audit/witness.py) matched every file across the two folders. A curator has one example.

## Two full-credit examples required

| Score in the pinned release | Count each model label | Count each distinct episode once |
|---|---:|---:|
| Beside the actions | 116 tasks | 107 tasks |
| Published outcome | 121 tasks | **114 tasks** |

The [documented loader](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/blob/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/README.md) identifies the published score. Keep rows with exactly one point. Group within task by the [episode file inventory](../docs/method.md#score-and-identity) when you need distinct recordings. Different files alone cannot establish independent attempts or correct answers.

* **121 → 114** holds the published score fixed. Tasks **090, 131, 152, 228, 235, 240, 257** each have two passing labels on one episode. The original [file checks](../data/witness.csv) cover 535 file pairs.
* **116 → 114** changes both choices. The same seven leave, **041, 064, 077, 169, 214** enter and 109 stay. [All 300 transitions](transitions.csv) include each comparison separately. All transition columns use two examples except `first_example`, which compares distinct episodes at one.
* **145 → 154** requires only one. Four more tasks join the five above. **065, 068, 094, 095** each rest on a single recording. Across the nine additions, 30 full-credit labels represent **27 distinct recordings**.
* **084** keeps two qualifying episodes even though [Gemma 4 31B drops from full credit to zero](../data/observations.csv#L547). Its distinct count falls from three to two. A task list would hide that loss.

At five examples both choices at opposite corners give 45 tasks, yet six enter and six leave. [All nine cutoffs](../data/thresholds.csv) show how much the answer depends on the minimum.

The [selective duplicate check](selective/README.md) shows why only nine comparisons could change eligibility once the sharing pattern was known. It also tests step counts against file inventories in four additional releases.

## Reproduce the inventory

Run from the repository root with Python 3.9 or later. No network or external packages are needed.

```sh
python3 -IBO followup/check.py
python3 -IBO followup/test_check.py
```

The check rebuilds both CSVs in memory from [2,700 observations](../data/observations.csv), compares every task and cutoff to the original tables and checks the witness IDs. Use `--write` to regenerate the CSVs. [Source replay](../docs/verification.md) separately checks the underlying files. The offline count does not repeat the byte downloads.

## Two-reader review protocol

The [source evidence check](evidence/README.md) verified recorded requests and final screen files for all 236 episodes. Requiring a final message would preserve only seven complete pairs.

No human verdicts have been collected. The [coordinator sample](sample.csv) includes all 134 numerical score changes on 118 distinct episodes across 36 tasks. Of these, 46 labels on 43 episodes cross full credit. Filter `new_task_pass=1` for the 27 additions. The script pairs each changed episode with one unused stable episode in the same domain, model and original score band. Shared episodes use the alphabetically first model. A digest breaks ties. This purposive sample cannot estimate the release-wide error rate.

```sh
# Point inputs to the existing cache from the source replay.
review=$(mktemp -d)
python3 -IBO followup/check.py --packet "$review/study" --inputs "$cache/inputs"
# Only after both readers finish their separate CSVs
python3 -IBO followup/check.py --compare "$review/study"
```

1. Keep `coordinator.csv` private. It maps fresh random IDs to archive members, inclusive byte ranges and file digests. Omitting `--inputs` gives model index lines and goal paths only. The script never downloads or opens serialized objects.
2. For each ID, prepare the original request, final screen and any necessary response or state evidence from an authorized, safe rendering. Do not unpickle archive files. Remove scores, model names, task IDs and account details. Use neutral file names. Give each reader their own shuffled sheet and the same evidence. Withhold the key, sample and this report.
3. Readers work separately. Mark `met` only when the evidence establishes every requirement, `unmet` for a demonstrated violation and `unclear` for missing or ambiguous evidence. Enter the file or step in `evidence_pointer` and explain the decisive fact in `reason`. A screen alone may omit a saved change.
4. Freeze both sheets before comparing. Record exact agreement and send disagreements and unresolved cases to a third reader before revealing grades. Retain original decisions. Report the changed and stable groups separately.

To test usefulness, randomly assign curators equal time on separate, comparable task sets with the documented loader alone or with deduplication. Compare independently confirmed distinct examples per hour and selection errors on held-out tasks. Keep these test traces out of training. If the loader does as well, retain the inventory as a curation aid. This audit establishes neither downstream misuse nor a new scoring method.
