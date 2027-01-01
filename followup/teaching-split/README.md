# Can you teach from one file and test on the other?

**Musa Emin Ozdem · ScienceToStartup · 30 December 2026**

Suppose you teach with the Simple examples from AgentHorizon and reserve the Main file for a test. All 605 test items have new item IDs. **329 share a recording ID with a lesson item.** The count comes from `steps_id` in the label files. It tells us which IDs recur. We did not compare the contents of the recordings or test learners.

[Lù and colleagues](https://arxiv.org/html/2610.11050v1) divided the files by difficulty. They did not present them as a lesson and an unseen test. Their [earlier split script](https://github.com/ServiceNow/agenthorizon/blob/ffd887315b22f919758a3b3e70953658f2dcf588/scripts/split_agenthorizon.py) explains why related tasks should stay together. We measured what that would cost a teacher using the released files.

## What can you still test?

Human annotators recorded two closely related tasks, A and B, in each family. The benchmark pairs each instruction with its own recording and also with the other recording. Reviewers retained every swapped example as a negative. After evidence review, 523 of 850 original matches remained as positives.

A **contrast** puts two recordings under one instruction. One satisfies it and the other misses a requirement. This differs from the browser study, where a curator needs two successful examples. In both cases the choice of what to count changes the available lessons.

| Keep Simple intact and exclude from Main anything sharing… | Test items left | Intact contrasts |
|---|---:|---:|
| An item ID | 605 | 70 |
| A recording ID | 276 | 23 |
| An instruction ID | 275 | 70 |
| Either recording or instruction ID | 198 | 23 |
| A sibling family | 117 | 23 |

The two files together hold **523 contrasts**. Simple contains 123 and Main contains 70. The other 330 straddle the files. Of the 425 families, at least 98 and at most 261 could hold both contrasts given the positive total alone. Matching the releases gives **203**. Only 23 families keep both in Simple and eight keep both in Main. [Results in both directions](overlap.csv)

## If you can move examples before teaching

Keep each family together. To preserve file sizes, **at least 192 items must move each way**. Preserving the original numbers of positives and negatives as well raises the minimum to **230 each way**. The tool below makes one such assignment, keeping 375 original Main items and 538 original Simple items on their sides. The new test has 287 complete contrasts and the lesson has 236. These assignments change the difficulty mix. They cannot reproduce benchmark scores on the published split.

The [calculation](method.md) uses source IDs. Different IDs can still show similar content. We did not inspect screens or measure whether people remember the examples. Keep the answer key and role mapping private. Present individual test items separately. Showing the paired counterpart can reveal the answer. Check the source terms before using the recordings.

## Would seeing a recording twice change a learner’s score?

A separate experiment could randomly assign learners to see a particular recording in a lesson or a comparable alternative. Both groups would take the same test, with graders unaware of the assignment. Score the repeated examples separately from transfer to unseen families. Verify the displayed content first. Comparing scores on the original and regrouped files alone would confound prior exposure with difficulty. No such experiment has run here.

## What if you can move only 200 items each way?

The best 605-item test under that limit has **257 positives**, 30 fewer than the original. All 257 form contrasts. This [worked assignment](method.md#an-assignment-you-can-check-by-hand) shows which 174 families to take by size and original Main count. Keeping families together protects the split at the cost of changing its class mix.

This follow-up to the original plan checks every exchange limit between 192 and 230. The [bound](method.md#an-exchange-limit) is simple. Round the limit down to an even number and add 57 to obtain the maximum possible test positives. At 200 and 201 the answer is 257. A limit of 202 raises it to 259. This counts items moved each way, without assigning a time cost to a transfer.

## What the review budget tells us

The [annotation partner](https://github.com/ServiceNow/agenthorizon/blob/ffd887315b22f919758a3b3e70953658f2dcf588/docs/benchmark-construction.md#contributor-effort) reported 1,445 hours for first review, 212.5 for failure-type review and 1,020 for second-stage review. That comes to **2,677.5 review hours**. Adding 3,400 annotation hours brings delivery to 6,077.5 hours against an initial estimate of 1,960. The reported total excludes setup and management.

Dividing the entire review budget by 523 gives **5.12 review hours per available contrast**. This charges the contrast set for all review work, including work on examples outside that set. The source supplies no per-item times. It cannot tell us how long a curator needs to select a pair, whether the new split improves learning, or whether grouping saves time in the [full-hour study](../curator-hours/). The original vendor reviewed the examples. No outside curator has tested this procedure here.

## Reproduce

Run from this folder with Python 3.11. The first two commands use only the aggregate family counts. The next two read two pinned label files and the review account. Neither downloads recordings.

~~~sh
python3.11 -IBO check.py
python3.11 -IBO test_split.py
python3.11 -IBO check.py --online
python3.11 -IBO test_split.py --online
~~~

Before teaching, create a new local file of item IDs and roles. Verify the copy you will actually use. Neither command uploads that file.

~~~sh
python3.11 -IBO check.py --online --assign new-file.csv
python3.11 -IBO check.py --online --verify-assignment new-file.csv
~~~

For an exchange limit of 200 per side, add `--max-exchanges 200` to both commands. You can also run `python3.11 -IBO check.py --max-exchanges 200` offline to see just the counts. The default limit of 230 preserves both class totals.

The verification command catches a mistake that class counts miss. Swapping the roles of two positive items from the same source file can preserve every total while putting siblings on opposite sides of the split. The check accepts reordered rows, verifies all 1,373 IDs and requires the published tie break. Another equally good assignment can fail that last check. Once students have seen the lesson, moving familiar material into the test cannot restore novelty.

[Main file](https://huggingface.co/datasets/ServiceNow/AgentHorizon/blob/c9fcd9fd857657cb86ae2b3cc35ea2271889bec1/AgentHorizon.jsonl) · [Simple file](https://huggingface.co/datasets/ServiceNow/AgentHorizon/blob/c9fcd9fd857657cb86ae2b3cc35ea2271889bec1/AgentHorizon-Simple.jsonl) · [Local plan](plan.md) · [Extension](extension.md)

OpenAI Codex prepared the analysis, text and checks for Musa Emin Ozdem. ServiceNow and the original contributors retain their rights. Only derived aggregate tables and original code are included.

*1 January 2027. GPT-6.2 Sol and GPT-6.1 Terra reviewed selected passages and calculations. These automated checks add no independent human observations.*
