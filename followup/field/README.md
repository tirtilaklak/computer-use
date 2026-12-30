# Can we measure a curator’s time from existing reviews?

Musa Emin Ozdem · ScienceToStartup · 30 December 2026

A curator needs two different, successful recordings for each lesson. Published reviews tell us which runs received passing marks. How long did it take someone to find a pair?

The [May WebArena-Pro archive](https://huggingface.co/datasets/webarenapro/agent_trajectory_reviews/tree/3fc1894a1e6ca4e6e6e5e7cb89a343c666cc5671) has 37 task IDs with at least two distinct runs rated solved. For 35 of those tasks, at least one pair carried ratings from different reviewer aliases. For 12, a single alias rated both runs of a pair. Ten allow either choice. Different aliases do not establish independent judgments, and different run IDs cannot prove that the recordings differ.

Each review has one timestamp. Order the 300 retained reviews by time within the four aliases. Of 296 adjacent events, **none** concerns two different runs of the same task. And the archive omitted 17 of 317 reviews in selecting this sample. Even consecutive timestamps can include breaks or other work.

The [AgentRewardBench annotation table](https://huggingface.co/datasets/McGill-NLP/agent-reward-bench/blob/b6d17e646009d6cb63d5dd7be78807b680693f61/data/annotations.csv) has 1,408 rows across both splits. It supplies no review duration or review timestamp. Neither source identifies valid pairs per hour. The missing estimate should stay blank.

## Reproduce the timestamp check

Run `python3.11 -B timing.py` with internet access. The script verifies both public downloads, recomputes [the aggregate counts](timing.json) and checks the saved results. It saves no individual rows, timestamps or reviewer aliases. See the [AgentRewardBench terms](TERMS.md).

## A timed test with new volunteers

[Try the curator study](https://sciencetostartup.com/research/tools/field-review/) if you curate browser runs and meet the posted eligibility criteria. Two displays give reviewers different information about four entries from the same task. One shows how many steps each run took. The other supplies a short code for the original source summary. Both show full credit.

The test uses [WebArena-Pro GenericAgent](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7) release metadata. The eight lists contain 32 actual entries. We selected cases after examining the outcomes, deliberately including ties and repeated recordings. The two blocks match the number of passing entries, distinct passing inventories and step-count patterns among the passes. Domain and row position can differ. Random assignment varies the order of blocks and displays. Neither display determines whether a run fulfilled the original request.

The measure counts valid pairs within equal decision budgets of 120 seconds per display, four lists at 30 seconds each. A valid pair has two full-credit entries with different file inventories. An inventory compares relative episode filenames, byte lengths and file digests. Two distinct inventories can still demonstrate similar behavior. The test excludes the work of preparing the inventories, inspecting video and confirming that the lesson meets its goal.

OpenAI Codex prepared the analysis and software checks for Musa Emin Ozdem. The archive counts come from earlier reviews by the source teams. They supply no participant outcomes for the new test. Only derived aggregates appear here. The upstream publications and datasets retain their respective terms.

## A separate study for volunteers

[Which two recordings would you keep?](https://sciencetostartup.com/research/tools/field-review/curator/) If you select or review browser-agent recordings, work through eight real WebArena-Pro lists. Each list allows 30 seconds. Contributions are optional. The [plan](plan.md) sets out eligibility, outcome definitions, withdrawals and the limits on interpretation. These are new studies. The [file digests](commitment.json) fix the inputs and answer keys before recruitment. Keys remain withheld during enrollment.

Researchers can also [reproduce the two external comparisons](https://sciencetostartup.com/research/tools/field-review/replicate/) from the original data. Freeze your own results before checking ours. Discrepancies are welcome.
