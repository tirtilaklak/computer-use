# External test plan

30 December 2026 · Musa Emin Ozdem · Prepared with OpenAI Codex

This local plan precedes computation of the paired counts and policy results. It has no independent timestamp. We saw the source schemas and split sizes, the paper's aggregate findings and the [earlier policy results](../decision/README.md). We chose [AgentRewardBench](https://huggingface.co/datasets/McGill-NLP/agent-reward-bench/tree/b6d17e646009d6cb63d5dd7be78807b680693f61) for its multiple agents per task and archived expert grades.

Use all five benchmark groups in the authors' test split. Use each benchmark and task ID as a unit. Join one functional judgment per model on that task. Use the first annotation per model and task as in the source scorer. Omit unsure primary success grades and count them. Treat a cumulative reward above 0.5 as an automated pass and only Successful as a human pass. Stop on missing judgments or ambiguous run identities. Keep counts of singletons separate. Count only tasks with two or more eligible runs in policy comparisons. Compare exact goal text across runs within each task and report a sensitivity analysis requiring a match. Also repeat using only runs whose additional success grades, if any, agree with the primary grade.

The primary test asks whether choosing the order by task still uses fewer expected checks than always inspecting automated passes first, with no cap. Report the difference even if zero or reversed. Give equal weight to tasks. At a cap of two checks per task compare expected pairs found and unresolved tasks. Include uniform and failures-first orders as baselines and report benchmark breakdowns. Count tasks with a human pair missed by filtering on two automated passes.

Use the [existing rule](../decision/check.py) unchanged. Start with automated passes if at least two exist. Otherwise start with failures. Break ties uniformly without replacement. Stop on the second human pass or when even passing all remaining runs would leave fewer than two. An unresolved task at the cap counts as open. Check results by exhaustive ordering. Use aggregate counts only. Avoid claims about time or new human judgments.
