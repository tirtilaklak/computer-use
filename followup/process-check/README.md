# Would you teach from two successful runs?

A curator wants two ways to complete the same task. Before putting them in a lesson, she wants to check that neither example loops or has a reported side effect. On 68 tasks with two or more successes, **the choice of runs mattered on eight tasks. On another eight, no pair passed this check.**

## Pick the pair

The [first analysis](../external/README.md) found 193 AgentRewardBench test IDs with identical goal text across runs. We kept the same split, task grouping and first expert rating for each model run. Of 1,106 runs across all test IDs, 295 earned a success. Among those, reviewers marked looping alone on 34, a side effect alone on six, both on four and neither on 251. No side-effect or loop rating was uncertain among those 295.

For the 68 matching-goal tasks with two successes or more, require an explicit “No” on both questions for each run. Add the optimality requirement in the last two rows.

| Requirement | Every pair qualifies | Some pairs | No pair | Tasks with a pair | Expected if chosen at random |
|---|---:|---:|---:|---:|---:|
| No loop or side effect reported | 52 | 8 | 8 | 60 | 55.67 |
| Also at least somewhat optimal | 49 | 10 | 9 | 59 | 53.50 |
| Also completely optimal | 33 | 14 | 21 | 47 | 38.83 |

A uniform draw picks two successful runs without replacement from each task. We divide the number of qualifying pairs by all possible successful pairs on that task and sum those fractions. Using every recorded rating to choose the pair could recover about four more tasks than a random draw under the first rule. Its cost in curator time is unknown.

**Keep automated failures in the candidate pool.** Requiring two automated passes first would hide 25 of the 60 tasks that retain a pair. In a further [check of the two filters](automation.csv), the remaining 35 tasks could still draw from every run. If we also discard individual runs that failed automation, just 33 tasks retain two qualifying runs. That difference matters if the training set contains only automated passes.

Taking the last rating or requiring agreement from every recorded rater left 58 of 66. Accepting any single rater who approved all requirements left 60 of 68. Across the full 300 IDs, including those with different goals, 76 of 87 retained a pair. [All 36 comparisons](pair-results.csv) include a check using literal IDs. Identical text alone cannot guarantee identical starting screens.

## Can three spot checks catch a bad step?

A second archive, [CUAStepBench](https://huggingface.co/datasets/ZJUSCL/CUAStepBench/blob/f6c558103e5ad092db0b09005a87e7380d62e510/README.md), records an overall result and individual action grades from one annotator. Of 278 records, 145 had a successful result. One success had no action grades. Four failures had gaps in the action indices. We excluded all five and verified that both ways of recording each action grade agreed.

Of the 144 remaining successes, **44 included a step marked bad** and 12 included at least two. Inspecting up to three positions per run uses 431 of 2,860 recorded grades.

| Where to look | Runs flagged out of 44 | Runs missed |
|---|---:|---:|
| First three | 13 | 31 |
| Last three | 19 | 25 |
| First, lower middle and last | 23 | 21 |
| Three at random, expected | 12.90 | 31.10 |

Spreading the checks found 10 of 21 flagged desktop runs, 10 of 20 mobile runs and three of three web runs. The web sample had only six successes. [Try other budgets](step-results.csv). At five evenly spaced positions, 16 of 44 still escaped. Increasing the budget moves the interior positions, so the new checks can miss an earlier hit.

For each run we use all positions if the budget permits. Otherwise we space the checks evenly, rounding down, or take a uniform sample without replacement. For one check the spread rule uses the lower middle. The random miss probability is the fraction of possible subsets made up entirely of good labels.

These are two separate archives and two different questions. A step marked bad can be recoverable. No flag certifies an example as suitable for a lesson. The [curator study](../curator-hours/) measures a different outcome, accepted examples per hour. Nothing here measures a person's speed or ability to recognize errors.

## Reproduce

From the repository root with Python 3.11, run the first two commands offline. The third command verifies pinned inputs, rebuilds [aggregate counts](counts.json) and checks both tables. It also rebuilds the additional filter comparison. The online rebuild makes over 1,300 public file requests. The last command checks the filter calculation offline. See [source terms](TERMS.md) before downloading.

~~~sh
python3.11 -IBO followup/process-check/check.py
python3.11 -IBO followup/process-check/test_process.py
python3.11 -IBO followup/process-check/check.py --online
python3.11 -IBO followup/process-check/automation.py
~~~

[Local plan](PLAN.md) · [AgentRewardBench](https://arxiv.org/abs/2504.08942) · [Source checks](source.py)

Musa Emin Ozdem · ScienceToStartup · 30 December 2026 Pacific time. OpenAI Codex prepared the analysis, code and text. This reuses published annotations. The original reviewers have not evaluated the proposed selection rules.
