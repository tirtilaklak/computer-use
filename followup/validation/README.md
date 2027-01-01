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

## Which instructions recur in the later release?

A teacher looking for a second opinion on a recording needs to know which run a grader saw. None of the 296 May run directories has the same name as a run in the later archive. We checked how much of the task itself carried over.

We joined the 169 reviewed task IDs to the [May task definitions](https://huggingface.co/datasets/webarenapro/task-intents-and-rubrics/tree/bcaa25c61b11ad68f74afeddd7eeb74f3c7d4231). For **107 tasks**, the instruction and the ordered list of websites matched a unique task in the [November test set](https://huggingface.co/datasets/WebArena-Pro/WebArena-Pro/tree/f3397d2a196aa34b4936772dc52a84fbec75d31a). For **26** of those tasks, the entire list of rubric texts also matched in order.

The table counts distinct May runs. A candidate pair consists of two automated passes on the same task. Both runs must also pass human review for the pair to survive.

| Match with November | May tasks | May runs | Tasks with a candidate pair | Pairs retained |
|---|---:|---:|---:|---:|
| Same instruction, sites and rubric text | 26 | 42 | 7 | 11 of 11 |
| Same instruction and sites, different rubric list | 81 | 143 | 13 | 26 of 35 |
| No exact instruction and site match | 62 | 111 | 20 | 34 of 47 |
| All reviewed tasks | 169 | 296 | 40 | 71 of 93 |

Even in the closest group, the two grading methods disagreed on three of the 42 runs. One lost a pass under human review and two gained one. All eleven candidate pairs survived because the lost pass came from a task without a second automated pass. Nine of the eleven pairs had different reviewer aliases across the two runs. That cannot establish reviewer independence.

The older and newer releases encode evaluations differently. No complete evaluation object matched across the 107 tasks. Matching rubric text cannot establish the same starting state or grading procedure. The groups differ in which tasks they contain, and pairs can share a run. These retrospective counts do not show that a change in wording caused a grade to change. Keep the grades with the May runs. They provide no verdict on the later recordings or a curator’s speed.

### What if a curator uses each run only once?

The 93 pairs share 103 automated passes on 40 tasks. The archive has one human rating for each of these 103 runs. Reviewers marked 89 of them solved. The four runs that received two ratings failed both ways and never entered this group.

Pair as many passes as possible within each task and use each run once at most. This leaves 45 pairs and 13 unused runs. Depending on which runs go together, **33 to 39 of the 45 pairs** keep both passes under the human ratings.

| Match with November | Automated passes on eligible tasks | Also passed human review | Pairs without reuse | Pairs retaining both passes |
|---|---:|---:|---:|---:|
| Same instruction, sites and rubric text | 16 | 16 | 7 | 7 |
| Same instruction and sites, different rubric list | 35 | 31 | 15 | 11 to 14 |
| No exact instruction and site match | 52 | 42 | 23 | 15 to 18 |
| All eligible tasks | 103 | 89 | 45 | 33 to 39 |

In the closest group, five tasks had two automated passes each. Two had three each. Those last two tasks contributed six of the original eleven pairs. With no reuse they contribute two. The seven tasks and their reviewers are still the same, so the seven pairs do not supply seven independent replications.

We added this check after examining the overlap. On a task with *n* automated passes, form *p* = ⌊*n*/2⌋ pairs. If *h* of the runs retain a human pass, grouping those runs together keeps up to ⌊*h*/2⌋ pairs. Spreading the *n* − *h* failures across different pairs leaves a minimum of max(0, *p* − (*n* − *h*)). Add the bounds across tasks. These are possible choices within the archive. No curator chose between them in this study.

### Check the comparison

The [source inventory](task-files.json) pins 21 JSON files per release. We compare the exact decoded `intent` and `sites` fields. For the stricter match, compare each May `eval.rubrics[].text` with the corresponding November `eval.nodes[].eval_config.rubric`. Require a nonempty list. The check stops on a duplicate task key and verifies all 35 available regrade targets against their saved evaluation digests.

Swapping the complete rows for matching and changed rubrics preserves the pooled totals. An earlier offline check accepted that swap. The offline check now verifies a separate SHA-256 digest for each group name and its full record. A second test shifts reviewer counts between groups while keeping their sum fixed. The public source checks confirmed the original numbers. Only the source join can establish which tasks belong in each group.

The first command reconstructs the [counts](task-overlap.json) from aggregate profiles. The second downloads the public definitions and review archive, then repeats the match. The last runs a separate SQL calculation in memory. It also tests the bounds by trying every pairing on tasks with up to eight passes. Omit `--online` from the last command to run the offline tests alone. No raw records are saved.

~~~sh
python3 -IBO followup/validation/task_overlap.py
python3 -IBO followup/validation/task_overlap.py --online
python3 -IBO followup/validation/test_task_overlap.py --online
~~~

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
