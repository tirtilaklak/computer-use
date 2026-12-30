# Would a curator keep the same two runs after review?

A curator who needs two successful examples faces two decisions. Does a task have enough examples, and which two should a learner see? In a [May 2026 review archive](https://huggingface.co/datasets/webarenapro/agent_trajectory_reviews/tree/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671), **40 tasks** had at least two runs marked solved by the automated evaluation. Archived human ratings supported every possible choice of two on **28** of them. On seven tasks the choice mattered. On five there was no pair left to show.

This exploratory check uses the archive’s `computed_outcome` and `human_outcome` fields. The archive supplies run IDs and ratings. It does not supply the files needed to establish recording identity. The check tests how a grade change affects selection. It cannot validate the [duplicate shortcut](../selective/README.md) or tell us how long a curator would take.

## Which tasks qualify?

The [source file](https://huggingface.co/datasets/webarenapro/agent_trajectory_reviews/blob/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671/traces_reviews.json) has 300 reviews of 296 distinct run IDs on 169 tasks. Only **76** tasks have at least two reviewed runs. The other 93 give no opportunity to compare a pair. A run passes when the field under consideration says `solved`.

| At least two passes | Human yes | Human no | Total |
|---|---:|---:|---:|
| Computed yes | 35 | 5 | 40 |
| Computed no | 2 | 34 | 36 |
| Total | 37 | 39 | 76 |

The net drop of three hides seven changes. All five losses occurred among the 23 tasks with exactly two computed passes. Two other tasks gained a second pass under the human ratings. Across all 296 runs, 138 passed both ways, 129 failed both ways, 21 passed only the automated evaluation and eight passed only human review.

## Which pair would a learner see?

Across the 40 qualifying tasks, 71 of 93 possible pairs of computed passes retained both human passes (**76.3%**). That gives a task with five passing runs ten times the weight of a task with two. Choosing a qualifying task uniformly, then choosing a pair uniformly within it, gives **76.9%** (923/1,200). These are exact calculations on overlapping pairs. No participant made these choices.

Five tasks illustrate the difference between the two decisions. Each had three computed passes. Human ratings retained two of the three. The task still qualifies, but only one of its three candidate pairs survives. A curator who checks only tasks with exactly two passes would miss this problem.

## What the archive can establish

* The archive capped each of six models at 50 reviews. Its count tables show that all 17 omitted reviews had human labels of `unsolved`. Four reviewer aliases account for 5, 94, 99 and 102 retained reviews. The archive does not establish that reviewers were blinded or that these tasks represent other releases.
* The [initial plan](protocol.md) stopped on repeated run IDs. A diagnostic had already shown preliminary review-level counts. The [amendment](amendment.md) records what was known when we changed the rule. Four run IDs each had two agreeing reviewers. All four runs failed both ways. Counting reviews would make 78 tasks look assessable instead of 76 but would add no passing pair. Requiring different models also left both lists unchanged.
* Requiring different reviewer aliases on the two runs leaves 33 tasks qualifying both ways, five only by computed grades and two only by human grades. This does not give two independent ratings per run. Dropping individual reviewers leaves 42 to 74 assessable tasks. [Full results](results.json) also show what happens when we drop each model in turn or change the minimum to one or three runs.
* The May run directories share no exact name with the 2,700 [later GenericAgent entries](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7). Those directory names carry October or November dates. Literal task IDs differ in format, and model families recur. We cannot rule out shared content. We did not join the ratings to later episodes or pool them with the [five releases](../selective/README.md).

## Can a curator identify duplicate entries cheaply?

We separately compared every pair of the nine GenericAgent entries within each of 300 tasks. Grouping by the released `source_trajectory_summary` path agreed with the full episode inventory for all 10,800 comparisons, including the 211 matches. Both retained 114 tasks with two different passing inventories. Grouping by step count alone lost tasks 149, 168 and 249.

The source path is a candidate shortcut for this release. Check it again before using it on a new export. In a [separate five-model collection](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_coding_agents/tree/e0736e66af0577acaf3a117ec1a065e4a98278bf), 203 tasks had two passing native result files with different hashes. Only 198 retained two distinct step counts. Native results can differ even if recordings coincide.

[Aggregate comparisons](signals.json) · Run `python3 -B followup/validation/signals.py` with curl to check both inventories from their pinned sources. This separate analysis was exploratory.

## Reproduce the check

From the repository root, use Python 3.9 or later. The offline check rebuilds the primary table, thresholds and pair counts from 27 aggregate task profiles. Each profile counts runs in the four combinations of computed and human ratings, then records how many tasks share those counts.

```sh
python3 -IBO followup/validation/check.py
python3 -IBO followup/validation/test_check.py
# Full verification requires curl and network access.
python3 -IBO followup/validation/check.py --online
python3 -IBO followup/validation/test_check.py --online
```

The online check verifies pinned digests for the reviews, the later checksum list and nine indexes. It reproduces the initial stop, applies the amendment and compares every field with the saved results. Add `--write` to the online check to regenerate the aggregate file. The online tests independently count distinct runs in SQLite and use combinations to verify both ways of weighting pairs. No raw rows, reviewer aliases or account details are saved.

OpenAI Codex prepared this analysis for Musa Emin Ozdem. All human judgments come from the cited archive. No new reader study took place.
