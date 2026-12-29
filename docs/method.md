# Which record should a curator count?

Consider two uses for a successful run. For a comparison of model configurations, the same run may belong in two columns. For a pair of examples to show students, the same recording in both folders would give them nothing to compare. We keep the model names and the IDs of the episode records so that either question can be answered.

## Release and boundaries

- The sole source for the browser counts is [WebArena-Pro, NeurIPS 2026 GenericAgent traces](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7), revision `4cd87da65623ce92a9bfe5de5f38a2f8b88837d7`. The [authors' paper](https://arxiv.org/abs/2611.17955v1) describes the benchmark.
- The SHA-256 of the [publisher's checksum file](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/blob/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/SHA256SUMS) is `2de2bb7bfb68c3679d22ce4e46ccb6c3e5781640f97e192f6c67946a774bdfc8`. The check establishes consistency with the pinned bytes. There is no independent signature verification.
- The selected test split contains the same 300 task IDs under each of nine model configurations. Model and task identify a row. A fresh execution or recovery supplies the same selected recording on both sides of a score comparison. No superseded attempt enters the calculation.
- [The release notes and loader](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/blob/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/README.md) already distinguish the selected outcome from the episode. The authors explained the [585 published successes](https://github.com/McGill-NLP/webarena-pro/issues/4) before this audit. A separate [CheckPaper comparison](https://github.com/checkpaper/audits/tree/main/2026/2611.17955-webarena-pro) concerns figures in the paper. Our counts describe one archived release.

## Score and identity

[Source retrieval](../audit/source.py) verifies the manifest and index, the 210,043-member inventory and the byte intervals for the selected files. The program checks HTTP ranges, archive records, names, sizes and SHA-256 values. The primary run reads both JSON summaries for every row. Both contain a field called `cum_reward`. The first is in `episode/summary_info.json`. The second is in `outcome/summary_info.json`. A successful record has a numeric value of exactly 1. The selected number must agree with the metadata reward and its pass flag. The separate [task check](../audit/taskinfo.py) matched all 2,700 scores to the selected task files.

For each episode, sort triples of relative file name, byte count and published SHA-256. Remove the shared prefix through the task directory and keep the path beginning with `episode/`. Serialize as compact ASCII JSON and take the SHA-256 of those bytes. A timestamp, an argument or a screenshot could distinguish two inventories even if a human considers the actions equivalent.

The 211 matching pairs occur only between Gemini 3.1 Pro and its Omni variant. All other groups are singletons. In every shared pair, both labels have the same episode score and the same published score. Grouping on the original summary and final step digests gives the same partition. The inventory comparison covers all 2,700 rows. [Direct byte comparisons](../audit/witness.py) cover only the seven tasks with at least two successful labels and only one successful record by published score. They read both copies of each file without deserializing the agent objects.

## Corrections

Of 2,700 pairs, 2,351 have identical summary bytes and 349 have different bytes. Of the latter, 134 have different numerical scores and 46 cross the full-credit threshold. The path to the selected result can include a repair, retry or offline regrade. The [history check](../audit/derive.py) follows each input digest from the episode summary to the corrected summary. It verifies the input and output scores, selection, timestamps and final digest. Folder numbering does not determine the order.

On task 073 for Gemma 4 26B, the input digest begins `d7490075`. The repair in folder 2 produces `baf08b2f`, which the regrade in folder 1 uses to produce `6e6c7c7c`. The original timeout is recorded in the episode experiment log around lines 670 and 695–697. The main replay uses the recorded corrections and does not read the log. Under the retained method, 34 rows also had a repair or retry. Removing all 35 rows with such steps still gives 145 tasks before and 154 after.

The [target check](../audit/targets.py) reads the declared evaluation digests across all 315 offline rows. It checks one distinct target definition per task at revision `c8ec3a776c72ab9b118f0ba8cc026687dc03709c`. These checks neither rerun a judge nor settle a disputed answer.

## Reading the files

| File under [data](../data/) | Unit and interpretation |
|---|---|
| [covered.csv](../data/covered.csv) | One of 154 tasks with a published success. A vertical bar separates distinct records, a plus joins model names on the same record. A 1 under `newly_covered` marks the nine additions. Rebuild with `python3 -B audit/covered.py` from the root. |
| [tasks.csv](../data/tasks.csv) | One of 300 tasks. The four counts combine a score source (`episode` or `published`) with a unit (`labels` or `unique`). Each count ranges from 0 to 9. |
| [observations.csv](../data/observations.csv) | One label on one task. See field definitions below. |
| [thresholds.csv](../data/thresholds.csv) | One minimum from 1 to 9. The four counts now refer to tasks reaching the minimum. The common, exclusive and net columns compare the first and last rules. |
| [results.json](../data/results.json) | Lists of affected IDs, sensitivities, corrections, within-task comparisons, movements and model totals. Each pair uses two labels on the same task. The version that skips a shared pair still compares both copies to other labels. The one-per-episode version removes that extra weight. |
| [targets.csv](../data/targets.csv) | One archive member per distinct target definition, including the digest of the evaluation and the revision. |
| [witness.csv](../data/witness.csv) | Two ranges per decisive pair. Start and end are inclusive offsets in bytes. Payload sizes exclude archive headers and padding. The range digest includes both, so it can differ between copies. |

### Observation fields

| Field | Meaning |
|---|---|
| task, model, line, domain | Numeric task ID, exact model key, one-based line of its published metadata file and the source's domain code |
| method | Original selection method as recorded by the publisher |
| pair, episode | Comparison fingerprint based on two files, then fingerprint based on the complete episode inventory |
| corrections, folders | Event names and folder numbers in verified order, joined by `>`. No history is recorded as `none` and `-` |
| episode_band, interim_band, selected_band | Zero, partial or full credit. Interim uses the input to the offline regrade if present, otherwise the final score |
| move | Sign of the numerical change, −1, 0 or 1, including changes within partial credit |
| episode_rank, selected_rank | Within-task dense ranks, lowest value 1. Ties have equal rank. The levels can differ across the two columns, so use `move` for a single row's change |

## Retrospective choices

The initial interest was whether tracing every correction could change a maintainer's decision to reuse a result. The one two-step case establishes an attribution difference. It offers no measured advantage over checking existing metadata when deciding which results are eligible. This report asks a narrower question about examples.

A local plan written on 29 December 2026 at 01:43 UTC (28 December in Seattle) included the full-credit filter and task coverage. Several motivating examples had been inspected. A second note at 01:47 UTC set out an exclusion for all 16 task IDs with possible prior exposure. Those IDs are 001, 024, 041, 044, 073, 086, 094, 095, 159, 161, 162, 163, 167, 169, 176 and 185. The exclusions and the eight individual development rows are explicit in [analyze.py](../audit/analyze.py). The lead comparison was chosen after preliminary results. These are sensitivity checks on one fixed release. There was no preregistration, held-out trial, or independent human grading.

## Report a discrepancy

Include the release revision, model, task ID, metadata line and the field that differs. A digest and the command that produced it are enough for a byte mismatch. Please keep browser content and any account information out of public reports.
