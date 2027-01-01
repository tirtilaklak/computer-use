# Should a second judge get a veto?

Musa Emin Ozdem · ScienceToStartup · 1 January 2027

**[Can another archive supply two examples per task?](osreward/)** OSReward contains 166 web recordings, 98 with a human pass. Each has a different task ID.

A teacher needs two successful demonstrations of the same browser task. A second automated judge can help choose between candidates or rule them out altogether. Which approach leaves the teacher with more pairs that human reviewers approved?

In the [Online-Mind2Web archive](https://github.com/OSU-NLP-Group/Online-Mind2Web/tree/1a8db93168d5d7870402b7f453160e1c557153c8/data/evaluation_results/online_mind2web_evaluation_results), requiring both judges to approve each candidate raised the share of selected pairs with two human passes from **77.3% to 83.7%**. It also ruled out 16 tasks. **Six of those tasks still had a pair that people marked successful.** Using the second judgment to rank candidates kept those six.

## What a teacher could select

[Xue and colleagues](https://arxiv.org/abs/2504.01382v4) published task-level human labels for six agents and two sets of WebJudge results. Section 4.1 reports at least two annotators, with a third resolving conflicts. The archive supplies the resolved decisions. It does not show how each person voted.

We found 271 tasks with all six agent entries executable and a verdict from both automated judges on each. We compared the same 1,626 entries across rules. A task qualifies when a judge accepts two or more entries from different agents. A selected pair counts only when both corresponding entries also have a human success label.

| Eligibility rule | Tasks offering a pair | Every pair survives | Some pairs survive | No pair survives | Chance of two human passes | Expected pairs across all 271 tasks |
|---|---:|---:|---:|---:|---:|---:|
| WebJudge with o4-mini | 155 | 108 | 26 | 21 | 77.3% | 119.80 |
| WebJudge with GPT-4o | 191 | 96 | 48 | 47 | 61.7% | 117.93 |
| Both must approve each entry | 139 | 107 | 21 | 11 | 83.7% | 116.37 |

“Some” means at least one pair survives and at least one fails. We gave each qualifying task equal weight and selected one of its eligible pairs uniformly. The final column counts one opportunity for each of the 271 tasks, including zero when none qualifies. Expected counts can be fractional. Nobody chose these pairs for a class.

The 155 o4-mini tasks illustrate why a second check matters. On 137, people also approved at least two entries. But only **134** retained at least one of the actual pairs proposed by o4-mini. Three tasks had two or more human passes without a full passing pair among the original candidates. Eighteen lost eligibility and 25 other tasks gained it. The total with two human successes rose to 162.

## What if the second judge ranks the options?

Start with the 155 tasks that o4-mini accepted. Pick a pair with the largest number of GPT-4o approvals. Break ties uniformly. Where both judges support at least one pair, this gives the same choices as a veto. Where they do not, the teacher still has a choice.

| How to choose | Tasks served | Expected pairs with two human passes |
|---|---:|---:|
| Uniform among o4-mini pairs | 155 | 119.80 |
| GPT-4o can exclude the task | 139 | 116.37 |
| GPT-4o ranks the options | 155 | 122.37 |
| Favor agents with better results on other tasks | 155 | 125.00 |

On the same 139 tasks, the extra judge raised the expected share of passing pairs from 81.9% to 83.7%. It improved the selection probability on seven tasks and worsened it on one. On the remaining 16 tasks, six had only passing choices and ten had none. Deciding whether to show those pairs depends on the cost of a poor example. In a hypothetical budget where a good pair earns one unit and skipping a task earns zero, showing all 16 adds value only if a bad pair costs less than 0.6 units. Six gains must cover ten losses.

The last rule uses historical human decisions. We split the 271 tasks deterministically into two groups of 136 and 135. For each agent, count what fraction of o4-mini passes on the other group also had a human pass. Prefer the pair with the highest sum of these fractions, breaking ties uniformly. This comparison presumes access to labels for earlier tasks. It did not reserve whole websites for testing.

A fixed agent order also matters. Taking the first two passing agents in the source paper’s Table 2 order gave 116 successful pairs. Reversing that order gave 130. [After seeing that difference](amendment.md), we checked [all 720 orders](order.json). Totals ranged from 111 to 131. In 96 orders, a fixed choice matched or exceeded 125. Choosing the best order from these results would use the very labels it was meant to predict.

## How we handled missing decisions

Our [first plan](plan.md) required all 300 tasks. The files did not meet that condition. We [revised the rule](amendment.md) before comparing the paired results. Each WebJudge release lacks nine SeeAct decisions and one Agent-E decision. The [data dictionary](https://github.com/OSU-NLP-Group/Online-Mind2Web/blob/1a8db93168d5d7870402b7f453160e1c557153c8/data/README.md) identifies 2 as non-execution. Twenty other entries carry that code. We used exact task IDs, matching task wording and the same agent column. Twenty-nine tasks lost at least one entry.

* Keeping all 300 tasks and using the 1,770 comparable entries left 165 eligible o4-mini tasks. The chance of drawing two human passes was 76.4%. Both judges together admitted 146 tasks at 83.3%. Removing one agent at a time from the fixed 271 left 114 to 151 qualifying o4-mini tasks at 75.4% to 81.0%.
* Counting every available o4-mini pair equally gives 711 of 861 (82.6%). That gives a task with six passes 15 times the weight of one with two. Forbidding reuse of an entry and taking as many pairs as possible leaves 247 slots. Between 190 and 207 pairs keep both human passes, depending on how the entries are paired.
* All six published human success rates in Table 2 match when we divide human successes by 300. The [agreement table](summary.json) reports comparisons on matched executable entries only. For example, SeeAct matches o4-mini on 247 of 291 (84.9%) against 85.3% in the paper. The project describes averaging leaderboard results over runs. Our numbers concern these files. Missing results and non-execution supply no evidence about a successful run.
* Two agent names cannot establish two different recordings. These entries share tasks and websites. Their resolved success labels cannot establish which examples teach well or how long they take to find.

## Do the individual labels agree with the paper?

The human success counts match all six entries in [Table 2](https://arxiv.org/pdf/2504.01382v4). We divided each count by the 300 scheduled tasks to check that table. For agreement, the “paired” columns instead use only the entries for which we have an executable task and both automated results. The paper and the archive need not describe the same run. These comparisons do not identify the reason for each difference.

| Agent | Human passes | Comparable entries | o4-mini paired | o4-mini paper | GPT-4o paired | GPT-4o paper |
|---|---:|---:|---:|---:|---:|---:|
| SeeAct | 92 | 291 | 84.9% | 85.3% | 87.3% | 86.7% |
| Agent-E | 84 | 297 | 86.2% | 86.3% | 87.5% | 86.0% |
| Browser Use | 90 | 299 | 89.3% | 89.3% | 82.9% | 81.4% |
| Claude Computer Use 3.5 | 87 | 300 | 87.0% | 87.0% | 88.3% | 86.3% |
| Claude Computer Use 3.7 | 169 | 293 | 81.9% | 82.3% | 79.9% | 79.1% |
| Operator | 184 | 290 | 83.1% | 83.7% | 82.1% | 81.8% |

## Reproduce the comparison

Use Python 3.11 in this directory. Only the standard library is required. Without a flag, the checks use the grouped counts. Add `--online` to each command for a fresh download of the [13 pinned files](sources.json), about 45 MB per command. The test includes a separate SQLite join that enumerates the pairs.

```sh
python3.11 -IBO pairs.py
python3.11 -IBO order.py
python3.11 -IBO test_pairs.py
```

Each row of [the grouped counts](frequencies.json) under `histograms` contains the number of available entries, machine passes, human passes, passes in common and tasks with those counts. For *a* automated passes including *k* also approved by people, a uniform pair has probability *k(k−1)/(a(a−1))* of retaining both human passes. The `tallies` rows record consensus availability, selection probabilities under the six rules in [the code](pairs.py), then the number of tasks. No task text or reviewer records are redistributed.

[Tianci Xue and colleagues](https://openreview.net/forum?id=6jZi4HSs6o) released the Online-Mind2Web dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), drawing on [Mind2Web by Xiang Deng and colleagues](https://proceedings.neurips.cc/paper_files/paper/2023/file/5950bf290a1570ea401bf98882128160-Paper-Datasets_and_Benchmarks.pdf). The grouped counts, selection rules and comparisons here are new analyses of those labels. OpenAI Codex prepared the calculations, software and text for Musa Emin Ozdem. These are archived human judgments from the original benchmark. No new participants supplied ratings.

## How much longer could ranking take?

Suppose a curator spends an hour working through the 271 tasks under the veto. Ranking could take about **three minutes and six seconds longer** before it loses its advantage in expected pairs with two human passes per hour. Nobody timed those tasks. This is a threshold for a future measurement.

On the 139 tasks both policies serve, the two rules make the same selection under uniform tie-breaking. The [fallback counts](order.json) cover 16 additional tasks. Ten have no pair with two human passes. Five have a single pair that passes. One has three possible pairs and all three pass. Those 16 tasks contribute exactly six successes. On the shared tasks the two policies have the same expected yield. Their realized difference can vary unless they break each shared tie the same way.

The [complete-task histograms](frequencies.json) give an expected 3,491/30 successful pairs for the veto and 3,671/30 for ranking. Divide the extra six by 3,491/30 to get **180/3491**, about 5.156%. At equal total time ranking wins. The veto wins on this rate when the extra time divided by the veto time exceeds 180/3491. Use the fraction for close decisions. Measure total time for both policies, including fruitless searches. The calculation divides expected counts by fixed total times for the workload. It does not average rates over random completion times. It does not test teaching quality or behavioral diversity.

Run `python3.11 -IBO decision_check.py` in this folder for the [offline calculation](decision_check.py). This exploratory check uses existing records. OpenAI Codex prepared it for Musa Emin Ozdem with input from GPT-6.2 Sol and GPT-6.1 Terra.

### Calculator correction

If every eligible task survives both judges, there is no fallback group. The reusable calculator in [pairs.py](pairs.py) now returns zero tasks and an undefined conditional rate for an empty group. With no qualifying pairs the all-task yield is zero. A missing input remains an error. We tested these cases on constructed records. The published counts are unchanged.
