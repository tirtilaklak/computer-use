# When can a duplicate change the list of eligible tasks?

Musa Emin Ozdem · ScienceToStartup · 30 December 2026

A curator needs two successful recordings per task. If three model labels earn full credit and at most two of them can share a recording, at least two recordings remain. Checking the duplicate can change which recordings to show, but the task qualifies either way.

In the [GenericAgent release](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/blob/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/README.md), only Gemini 3.1 Pro and its Omni variant shared episode inventories. **Nine comparisons** between those two labels reproduced all 300 eligibility decisions once we knew that pattern. The pattern itself took a full inventory check to verify.

## Where the nine comparisons came from

The [2,700 observations](../../data/observations.csv) cover nine configurations per task. A published reward of exactly one counts as full credit. Across 10,800 within-task pairs of labels, 211 shared an [episode inventory](../../docs/method.md#score-and-identity). All 211 involved the same two variants. We found this rule on the release used to evaluate it.

* **179 tasks** had fewer than two full-credit labels. None qualified.
* **102 tasks** had at least three. All qualified.
* **19 tasks** had exactly two. Ten included a label outside the two variants. The other nine needed a comparison. Seven had one recording each and two had distinct recordings.

The full inventory check qualified **114 of 300 tasks (38%)**. Here is how the alternatives compared with it.

| Rule | Qualified | Wrongly included | Wrongly excluded |
|---|---:|---:|---:|
| Count passing labels | 121 | 7 | 0 |
| Always count the two variants as one when both pass | 112 | 0 | 2 |
| Compare episode inventories only on the nine tasks | 114 | 0 | 0 |
| Compare the original summary and final step digests only on those tasks | 114 | 0 | 0 |

Both variants passed on 83 tasks. A curator already checking just those pairs could skip 74 comparisons when building the list. This calculation excludes the initial check of the sharing pattern. The number of comparisons says little about preparation time, especially when software can group the whole table at once.

## Why a matching step count is weak evidence

The two variants took the same number of steps on 234 tasks. On 23 of those tasks the episode inventories differed. All 23 fell outside the nine decisive comparisons, so comparing the two variants’ step counts on those nine tasks gave the right list.

We checked this failure mode on four additional WebArena-Pro releases. The 1,200 traces cover the same 300 task IDs. Neither original variant appears here. Every pair within a task had distinct trial inventories, and the published trajectory file digests differed in every pair. Grouping passing entries by step count would still have excluded **7 of 199 eligible tasks** across the four releases. Four of those errors occurred among the 33 tasks with exactly two passing labels.

| Models compared | Within-task pairs | Same step count | Tasks with at least two distinct passing trials | Tasks lost by merging equal step counts |
|---|---:|---:|---:|---:|
| Codex Astra and Sol | 300 | 46 | 169 | 26 |
| Gemini CLI Neon and Carbon | 300 | 34 | 146 | 24 |
| All four models together | 1,800 | 179 | 199 | 7 |

The first two rows restrict the choice to one pair of models. The last row includes the cross-family pairs as well. A third passing label with a different step count can keep a task on the list. These rows overlap.

This negative control tests whether step counts can stand in for file identity. It supplies no new shared pair on which to test the original shortcut. The releases differ in runtime and grading details. A file name or timestamp alone can distinguish two inventories. Neither a distinct inventory nor a different trajectory digest establishes independent behavior or fulfillment of the request.

## Check the evidence

Run from the repository root with Python 3.9 or later.

```sh
python3 -IBO followup/selective/check.py
python3 -IBO followup/selective/test_check.py
# Include the five public sources. Requires curl and network access.
python3 -IBO followup/selective/check.py --online
```

The offline replay compares every original decision with full inventory grouping. It stops if another label shares an inventory or the two-file fingerprints disagree with the inventory groups. Tests cover all 512 sets of passing labels under both possible sharing states. The [aggregate results](results.json) include the full confusion tables. Positive means the task qualified.

The [source replay](sources.py) pins each revision and its checksum list. It checks the original scores against the published metadata and reconstructs the episode fingerprints. For the additional releases it reads the selected indexes and all 24 file inventories. Each inventory covers the files under `trial/`. The comparison uses each relative file path together with its size and published SHA-256. It checks `agent/trajectory.json` separately. Adjacent task or outcome files stay outside the trial. No trace archives are needed. The online check reproduces the step counts and all additional comparisons.

| WebArena-Pro source | Selected rows | Full credit |
|---|---:|---:|
| [GenericAgent](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7) | 2,700 | 585 |
| [Codex GPT-6.2 Astra](https://huggingface.co/datasets/WebArena-Pro/traces_codex_gpt-6.2_astra_high/tree/fe1c9f27ca6bd5e44dda6c74593a04df0fbf43e0) | 300 | 192 |
| [Codex GPT-6.2 Sol](https://huggingface.co/datasets/WebArena-Pro/traces_codex_gpt-6.2_sol_high/tree/3782609b34fa78c954e54e0829f34c8b293b77fa) | 300 | 183 |
| [Gemini CLI Neon](https://huggingface.co/datasets/WebArena-Pro/traces_gemini_cli_gemini-4-neon_high/tree/e9d98c85b69a64dd8f897fa007eea423b4e7728b) | 300 | 185 |
| [Gemini CLI Carbon](https://huggingface.co/datasets/WebArena-Pro/traces_gemini_cli_gemini-4-carbon_high/tree/4b119c23c7157bc1eed2e9e1ceee426a6959d4c3) | 300 | 160 |

## Before using this rule elsewhere

Check the sharing pattern again on each new release. If other labels can share an inventory, use full grouping. Even with the original pattern, check the actual pair before showing it to a learner.

A separate trial could give curators equal time on previously unseen tasks using the published loader alone, full grouping or selective checks. Include preparation in the clock. Count distinct recordings independently confirmed to fulfill the request per curator-hour. Retain selective checks only if they preserve the number of verified examples at lower cost.

OpenAI Codex prepared this analysis for Musa Emin Ozdem. It uses no participant results or human judgments. The [timed pilot](../../pilot/README.md) and the [236-episode review](../README.md#two-reader-review-protocol) address separate questions.
