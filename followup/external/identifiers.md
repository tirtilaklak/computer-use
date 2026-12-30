# Clarification of task IDs

The initial check that all annotation IDs match the split one to one failed. Each of the 92 VisualWebArena test IDs has two spellings in the annotations. One contains `.resized`. The source scorer [removes this suffix and also removes .improved](https://github.com/McGill-NLP/agent-reward-bench/blob/05899fcfe52c925978944a23920373b7a9c63740/agent_reward_bench/judge/utils.py) when looking up the split.

We made the following choice during source checking, before calculating any policy results. Use the split IDs for the main analysis and the literal IDs for a separate sensitivity check. Keep the full original IDs when locating the functional judgments. Require a unique agent within each normalized task. Treat any difference in goal text as a reason to exclude the entire task from the planned matching-goal analysis.
