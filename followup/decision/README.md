# Which run should a curator review first?

Musa Emin Ozdem · Exploratory follow-up to [Which Browser Tasks Have a Successful Example?](../../paper/paper.pdf)

A curator needs two successful runs for each task. With just two reviews per task, starting with automated passes finds the most pairs of the four orders tested. But if the curator also needs to settle which tasks lack a pair, **choosing the order by task saves an expected 14 reviews across all 76 tasks** compared with always checking automated passes first.

In the [May 2026 WebArena-Pro archive](https://huggingface.co/datasets/webarenapro/agent_trajectory_reviews/blob/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671/traces_reviews.json), 76 tasks have at least two distinct run IDs. Forty have at least two automated passes. For those 40, check passes first. For the other 36, check automated failures first. Only 17 of these have both labels, so only those 17 actually change order. On a task with only two runs, for instance, one human rejection settles the question. Starting with the likely rejection can spare the second check.

## What a review budget buys

Each check reveals the archived human grade of one run. Stop at two human passes, or once even passing every remaining run would leave fewer than two. At the cap, leave an open question unresolved. The order within each group is uniformly random without replacement. The table gives averages over all possible orders, summed across the 76 tasks. The cap applies separately to each task.

| Review order | Checks at cap 2 | Pairs found at cap 2 | Unresolved at cap 2 | Checks to settle all 76 | Largest number needed on any task |
|---|---:|---:|---:|---:|---:|
| Random | 133 | 29.60 | 15.07 | 152.57 | 5 |
| Passes first | 138 | 32.10 | 13.90 | 155.23 | 4 |
| Failures first | 128 | 28.43 | 13.57 | 147.73 | 5 |
| Choose by task | 128 | 31.77 | 10.23 | 141.23 | 4 |

Without a cap, all four orders identify the same 37 tasks with a pair and 39 without. **Keep the automated failures available.** Dropping every task with fewer than two automated passes would lose two of the 37. The [earlier comparison](../validation/README.md) shows the full cross-tabulation.

The archive has 300 ratings on 296 run IDs. Four IDs have two agreeing ratings. We count each ID once and set aside 93 tasks with just one ID. Only the label `solved` passes. A different ID cannot establish a different recording. The archive capped each model at 50 reviews and omitted 17 human failures. This retrospective calculation treats every check as equally costly. It cannot establish the time a reviewer would spend, agreement with a new reviewer, or which order would work best elsewhere.

## Reproduce the comparison

From the repository root with Python 3.11 or later, run the first command offline. The second also checks the source digest, collapses repeated IDs and reconstructs the [27 task profiles](../validation/results.json) in memory.

```sh
python3 -B followup/decision/check.py
python3 -B followup/decision/check.py --online
```

The calculation weights each next draw by the counts still available. A separate check enumerates permutations and locates the second pass or the failure that makes a pair impossible. The two must agree exactly on every assessable profile and every cap from one through six. [Exact totals](results.json) include unresolved tasks. Use `--write` to regenerate them.

OpenAI Codex prepared this follow-up for Musa Emin Ozdem. No new human review took place. [Reuse and attribution](../../NOTICE.md)
