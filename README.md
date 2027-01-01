# Which Browser Tasks Have a Successful Example?

**Musa Emin Ozdem** · [ORCID](https://orcid.org/0009-0002-9130-9101) · ScienceToStartup · 28 December 2026

[NIH contributors to the paper](CREDITS.md)

**[Field study for browser curators](https://sciencetostartup.com/research/tools/field-review/curator/)** If you’ve selected or reviewed browser-agent recordings for a dataset, evaluation or class, try eight real WebArena-Pro lists. You have 30 seconds per list. Check [eligibility](followup/field/plan.md#eligibility-and-independence) before opening the source files or trying the other exercises. Anyone who has seen the key or taken a related pilot is ineligible.

Independent adults can choose one field study and take part once, without help. The study is unpaid. You can see your summary without sharing your answers. Entries close at 00:00 UTC on 1 February 2027. If you share, save your private code to [withdraw](https://sciencetostartup.com/research/tools/field-review/withdraw/) before 00:00 UTC on 8 February 2027.

**For independent labs** · [Compare two full hours of curation](https://sciencetostartup.com/research/tools/field-review/replicate/#curator-lab) with eight curators, or [reproduce the archived counts](followup/replay/) before reading our results. The short volunteer study measures choices under a time limit. The full-hour comparison counts the teaching examples that independent judges accept per hour. [What earlier reviewers checked](followup/field/README.md) · [Independent reproduction](https://sciencetostartup.com/research/tools/field-review/replicate/)

**[Should a second browser judge get a veto?](followup/browser-reviews/pair-check/)** Requiring two approvals raised expected pair precision from 77.3% to 83.7% on Online-Mind2Web. It ruled out 16 tasks. Six still offered a pair with two human passes. In [a separate Microsoft archive](followup/browser-reviews/), eight rejected runs with high process scores had unanimous human approval before reviewers saw the automated verdict.

**[How far do earlier human reviews carry over?](followup/validation/)** The instructions and sites matched on 107 tasks across two releases. The ordered rubric text matched on 26 of those tasks. On seven of those tasks, every one of the 11 possible pairs retained both passes under the archived human grades. The earlier reviews cover earlier recordings.

**[Can you teach from Simple and test on Main?](followup/teaching-split/)** In AgentHorizon, 329 of 605 Main items share a recording ID with Simple. We checked ID reuse only. The files group tasks by difficulty. To keep related tasks together and preserve both file sizes and class counts, move at least 230 items each way before teaching. If families must stay together, a limit of 200 exchanges each way allows at most 257 positives in the 605-item test.

**[Would you teach from two successful runs?](followup/process-check/)** Requiring no reported loops or side effects left a pair on 60 of 68 tasks. In a separate archive, checking three positions missed 21 of 44 successful runs with a step marked bad.

**[Measure accepted examples per curator-hour](followup/curator-hours/)** Two shifts, matched tasks and separate reviewers. Repeated inventories account for 7,293 of 88,695 recorded agent steps. Whether checking for them saves a curator time remains open. [Record your own calculation before comparing counts](followup/replay/).

**[Try the three-case study](https://sciencetostartup.com/research/tools/review-study/browser/)** Do you have two successful recordings? Adults can volunteer once, before reading the solution. Sharing answers is optional. [Study plan](followup/experiment/protocol.md)

**[Test on an outside dataset](followup/external/README.md)** Of 193 AgentRewardBench task IDs with identical goal text across runs, 68 had at least two expert passes. Requiring two automatic passes would have missed 29 of those 68.

A researcher needs an example of a browser agent finding the earliest flight from San Francisco to Seattle. The nine summaries next to the recorded actions contain no full-credit result. The published outcomes for the same task give eight model labels full credit. Two of those labels point to the same recording. That leaves seven records to inspect.

Which of the other tasks would a curator miss? The [WebArena-Pro authors](https://arxiv.org/abs/2611.17955v1) explain how to find the selected outcome. Their [release notes](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/blob/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/README.md) also explain why two model configurations can share a run. This audit measures what those choices mean for a list of examples.

[Report](paper/paper.pdf) · [Permanent record](https://doi.org/10.5281/zenodo.25735850) · [Interactive review](https://sciencetostartup.com/research/computer-use/demo/) · [Hugging Face](https://huggingface.co/datasets/muse26/browser-task-coverage) · [154 qualifying tasks](data/covered.csv) · [All 300 tasks](data/tasks.csv) · [How the fields work](docs/method.md) · [Reproduce from the source](docs/verification.md) · [Citation](CITATION.cff)

**[New analysis · Which run should a curator review first?](followup/decision/README.md)** · [Reproduce offline](followup/decision/check.py)

## Which two examples survive a human review?

Of 169 tasks with archived human grades, [107 match the later instructions and site lists](followup/validation/README.md#which-instructions-recur-in-the-later-release). Only 26 also match the wording and order of every rubric. The grades apply to the older runs.

Across that archive, 71 of 93 possible pairs of automatically successful runs kept both passes under archived human ratings. On five of 40 eligible tasks, no pair survived. [Check the source, sampling limits and changed counting rule](followup/validation/README.md). This comparison concerns grades. It cannot establish that the two recordings are different.

## Which two runs would you show a learner?

[Volunteer for the timed pilot](https://sciencetostartup.com/research/tools/computer-use/) · [Read the design and verify the launch page](pilot/README.md)

You have four entries and twenty seconds to pick two recordings for a lesson. We’re testing whether a recording ID helps you spot when two passing entries point to the same example. The [separate review of 236 episodes](followup/README.md#two-reader-review-protocol) asks whether the assistant fulfilled the original request.

## How many tasks have two distinct successful recordings?

[Follow-up analysis and checks](followup/README.md) · [Companion essay](https://musaeminozdem.com/writing/two-numbers-for-the-same-flight)

The [selective duplicate check](followup/selective/README.md) shows why only nine comparisons could change eligibility once the sharing pattern was known. It also tests step counts against file inventories in four additional releases.

OpenAI Codex agents prepared the follow-up for Musa Emin Ozdem. It has not had independent human review. The linked paper records the original contributions.

[Eight studies of agent evaluation](https://sciencetostartup.com/research/agent-evaluation/)

[SWE-CI](https://sciencetostartup.com/research/when-the-pass-count-holds/) · [SREGym](https://sciencetostartup.com/research/sre-incident-diagnosis/) · [RSIBench](https://sciencetostartup.com/research/recursive-self-improvement/) · [Ramsey checkpoints](https://sciencetostartup.com/research/scientific-discovery/) · [WebArena-Pro](https://sciencetostartup.com/research/computer-use/) · [DuplexWorld-Omni](https://sciencetostartup.com/research/multimodal-agents/) · [DivEMT and QE4PE](https://sciencetostartup.com/research/economically-valuable-knowledge-work/) · [MMLU-Pro debate](https://sciencetostartup.com/research/multi-agent-calibration/)

## The answer for this release

**154 of 300 tasks** have a full-credit example under the published scores. The scores beside the actions cover 145. All 145 survive. Tasks **041, 064, 065, 068, 077, 094, 095, 169 and 214** join the list. The criterion is an exact score of one. No reviewer has independently graded the agent's work in this study.

| Successful examples required | Episode score, labels | Episode score, distinct records | Published score, labels | Published score, distinct records |
|---|---:|---:|---:|---:|
| At least one | 145 | 145 | 154 | 154 |
| At least two | 116 | 107 | 121 | 114 |
| At least five | 45 | 39 | 53 | 45 |

Counting a shared record once preserves at least one passing example. With two required, seven tasks qualify by published label but lack a second successful record. The program [compared every file](data/witness.csv) in both copies for tasks 090, 131, 152, 228, 235, 240 and 257. All 535 pairs of files matched byte for byte.

There is one important exception for someone replacing a recording. On task 084 the Gemma 4 31B run loses full credit. Two other records still qualify, so a list of covered tasks alone would miss the change.

## Try the review

Download [Start.html](explorer/Start.html) and open it locally. Inspect 064, 089 and 090. Change the minimum number of examples and check what happens to the names on the list. The [guide](explorer/README.md) includes the practice exercise and instructions for rebuilding the single file.

To print the qualifying IDs without installing any packages, run this from the repository root.

```sh
python3 - <<'PY'
import csv
with open("data/tasks.csv", newline="") as f:
    ids = [r["task"].zfill(3) for r in csv.DictReader(f) if int(r["published_unique"]) >= 1]
print(len(ids), *ids)
PY
```

## Reproduce the work

Python 3.9 or newer is sufficient for the main analysis. The following commands work offline on a clean checkout. They check the derived records and recalculate the tables and figure counts. Four tests that require local copies of the source skip when the cache is absent.

```sh
python3 -IB verify.py
python3 -IB paper/check_figures.py
python3 -BO audit/covered.py --check
python3 -IBO -m unittest discover -s tests -v
```

For a check against the original files, follow [the retrieval instructions](docs/verification.md). The code checks a specific [public release](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7). It requests small parts of the archives, validates each retrieved member and reads scores from JSON. It never loads serialized agent objects. Keep downloads outside this checkout. Only the derived comparisons are included here.

| Where to look | What it establishes |
|---|---|
| [Source checks](audit/source.py) and [score histories](audit/derive.py) | Which model and task each file belongs to and how a correction connects to the earlier summary |
| [Observations](data/observations.csv) and [analysis](audit/analyze.py) | The two grades as categories, the direction of movement, ranks, and group memberships |
| [All minimums](data/thresholds.csv) and [results](data/results.json) | Who enters, who leaves, which changes survive exclusions, and how ties affect comparisons |
| [Target checks](audit/targets.py) and [paired-file checks](audit/witness.py) | Whether the evaluation definition agrees within a task and whether the seven decisive pairs contain identical files |
| [Report source](paper/paper.tex) | Figures and tables. From the paper directory, run `tectonic paper.tex` to rebuild the PDF. |

## What the counts leave open

Episodes can differ in metadata while recording similar actions. A different record does not establish an independent trial. This release is a selected test split. Keep it separate from training data. The exercise cannot establish whether a judge was right, how a model would behave in a fresh execution, or whether anyone relied on a superseded score.

**Replication request.** For one of the nine additions, compare a successful recording against the original request and available evidence. [Open an issue](https://github.com/tirtilaklak/computer-use/issues/new) with the release revision, task ID, model, decision rule and a precise pointer to the evidence. Omit account details, screenshots and answers. Record an unresolved judgment when the source is insufficient.

## A separate benchmark check

[AndroidWorld issue 409](https://github.com/google-research/android_world/issues/409) records the result. The [calendar study](calendar/README.md) tests whether a task asking for a meeting that repeats forever accepts a series with an end date. It includes a small patch proposal, 44 controlled SQLite cases and a second check of calendar dates. These synthetic cases contribute no observations to the WebArena-Pro analysis.

## Attribution

Musa Emin Ozdem directed the project, chose the main comparison and verified the code, figures and underlying records. OpenAI Codex agents retrieved the data and wrote the analysis code and tests. Separate agents checked the results. Codex also drafted the report and figures, built the interactive exercise and wrote its guide. The checks share a model family. They are distinct from independent human peer review.

Cite [the WebArena-Pro study](https://arxiv.org/abs/2611.17955v1) and [its release](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7) separately. See the [license](NOTICE.md) for the original code, writing and compilation of statistics, and the AndroidWorld notice for the proposed patch.

[Software license](LICENSE) · [Rights and attribution for other materials](NOTICE.md)
