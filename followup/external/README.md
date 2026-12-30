# Which browser runs should a curator check first?

Musa Emin Ozdem · 30 December 2026 · External test of the [review order](../decision/README.md)

A curator needs two successful examples of the same browser task. In [AgentRewardBench](https://arxiv.org/abs/2504.08942), **193 test IDs had identical goal text across runs**. The archived expert grades gave 68 of those tasks at least two passes. Requiring two automated passes before considering a task would have missed **29 of the 68**.

Keep the automated failures available for review. With only two checks per task, starting with automated passes found the most pairs of the four orders tested. When the curator needed a decision on every task, choosing the order by task saved eight expected checks across these 193 tasks.

## What changes across the full test split?

The [test plan](protocol.md) covered all 300 task IDs in the authors’ test split. On 107 IDs the goal text varied between runs. The full comparison therefore answers a question about benchmark IDs. A curator looking for two examples of one request should also inspect the instructions and starting conditions. Even identical goal text can refer to different screens.

Across the 300 IDs, 47 had two or more passes under both grading systems. Another five qualified only under automated scores and 40 only under expert grades. The remaining 208 qualified under neither.

One check reveals one archived expert grade. Stop after two passes or once a second pass is impossible. To choose by task, start with automated passes when at least two exist. Otherwise start with failures. Ties are random without replacement. With a cap of two checks per ID, each order used 600 checks. The final column removes the cap.

| Order | IDs with a pair found at two checks | IDs still open at two checks | Checks to settle all 300 |
|---|---:|---:|---:|
| Random | 45.83 | 202.83 | 834.83 |
| Passes first | 60.83 | 192.00 | 821.42 |
| Failures first | 36.33 | 203.00 | 834.08 |
| Choose by task | 57.17 | 181.17 | 804.92 |

These are expectations over possible orders. Choosing by task saved **16.5 checks** compared with always starting with passes. It changed the order only on the 48 IDs with exactly one automated pass. On 24 it saved checks on average, on 12 it cost more and on 12 it made no difference to the expected count.

| Benchmark | Test IDs | IDs with an expert pair | Of those, missed by the automated filter | Expected checks saved |
|---|---:|---:|---:|---:|
| AssistantBench | 27 | 2 | 2 | 1 |
| VisualWebArena | 92 | 22 | 9 | 12.5 |
| WebArena | 78 | 39 | 19 | 1 |
| WorkArena | 16 | 9 | 0 | 1 |
| WorkArena++ | 87 | 15 | 10 | 1 |

VisualWebArena accounts for 12.5 of the 16.5 checks saved. An exploratory breakdown explains why. On 15 VisualWebArena IDs, the automated scorer passed one of three runs and the experts agreed on all three grades. Reviewing the two failures first settled each ID in two checks. Starting with the pass took three. Other IDs in that benchmark reduced the gain by 2.5 checks in expectation.

## Which records count?

[Lù and colleagues](https://arxiv.org/html/2504.08942v2) released [annotations and functional judgments](https://huggingface.co/datasets/McGill-NLP/agent-reward-bench/tree/b6d17e646009d6cb63d5dd7be78807b680693f61). We used their [scoring convention](https://github.com/McGill-NLP/agent-reward-bench/blob/05899fcfe52c925978944a23920373b7a9c63740/scripts/score_judgments.py). Cumulative reward above 0.5 counts as an automated pass. The first annotation for a model on a task supplies the expert grade. Only `Successful` passes.

* The test split has 1,190 ratings on 1,106 distinct run directory names. No primary success grade was unsure. Of 84 runs with multiple ratings, nine had differing success grades. Excluding those nine leaves 85 IDs with an expert pair and saves 17⅓ expected checks.
* The [ID clarification](identifiers.md) records a choice made during source checks before computing policy results. We grouped runs using the authors’ split IDs. Keeping the literal spellings separate leaves 92 singletons outside the comparison. Among 300 remaining groups, 72 have an expert pair and choosing by task saves 24 expected checks.
* Requiring identical goal text leaves 708 runs on 193 IDs. The two orders take 521.75 and 513.75 expected checks to settle them all. With a cap of two, passes first finds 46.33 pairs in expectation and choosing by task finds 43.

The original annotators could discuss uncertain cases. This test assumes every check costs the same. It measures neither review time nor agreement with a new reviewer. Different directory names cannot establish that the recordings differ. We kept this archive separate from [WebArena-Pro](../validation/README.md).

## Reproduce the comparison

Use Python 3.11 from the repository root. The first command checks the aggregate profiles offline. The second also reads two CSVs and 1,106 small judgment files from the pinned public release. It checks source digests and rebuilds the profiles in memory.

```sh
python3.11 -B followup/external/check.py
python3.11 -B followup/external/check.py --online
```

Each row in [profiles.json](profiles.json) counts runs passing both evaluations, only the automated evaluation, only expert review and neither. The last number counts IDs with that profile. The `runs` and `pair` arrays in [results.json](results.json) follow the same order for individual runs and qualifying IDs. The program checks the original calculation by enumerating every order on each profile. Add `--write` to regenerate the results.

OpenAI Codex prepared this analysis for Musa Emin Ozdem. All human grades came from AgentRewardBench. No new human review took place. The [repository licenses](../../NOTICE.md) cover the original work here. No source rows, goals or reviewer identifiers are distributed. The [AgentRewardBench terms of use](https://huggingface.co/datasets/McGill-NLP/agent-reward-bench/blob/b6d17e646009d6cb63d5dd7be78807b680693f61/README.md#terms-of-use) apply to source downloads and are included in [TERMS.md](TERMS.md). They require lawful use, respect for third-party rights and terms, and a valid basis for research use under applicable copyright law. Include the upstream terms with any dataset derivatives.
