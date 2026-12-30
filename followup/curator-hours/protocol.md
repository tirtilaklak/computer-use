# How many usable browser examples can a curator deliver in one hour?

Ozdem-Field-Check-1.0 · Independent lab protocol · Musa Emin Ozdem

A lab deciding whether to group recordings has to pay for the grouping time. Compare what working curators deliver in two full hours, one with the published loader alone and one with the same loader plus inventory grouping. Count individual examples that pass independent human review. This packet contains no participant results. Keep this comparison separate from Field-1.0.

## Before anyone sees a task

Get consent, set a withdrawal deadline and follow your institution’s review rules. Use only authorized, held-out recordings. Record which [WebArena-Pro loader](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7) or equivalent you used. Freeze the intended lesson, success criteria, loader version, settings, baseline library, pay or budget basis, rest interval, roster and exclusions. Verify that each code represents a different independent working curator. Keep the identity key outside this packet.

Form two unseen pools A and B. Match each A task to a different B task by domain, difficulty, starting conditions, number of recordings and likely duplicate burden. Keep related tasks, recordings and aliases together in one pool. Supply enough work for a full hour. Use fresh workspaces, equivalent hardware and identical instructions. Keep curators from sharing cases.

Use Python 3.11 offline. The example command creates a blank allocation for eight curators and 40 matched task pairs. Set both numbers before drawing once. Freeze the output privately and score a copy.

~~~sh
python3.11 -B test_check.py
python3.11 -IB check.py assign 8 40 paid > allocation.json
~~~

Use `budgeted` for reserved work hours. Odd task codes belong to A and the following even codes to B. Each block of four curators receives all four combinations of first method and first pool in random order. Keep slot order. Each person switches both method and pool after the fixed break.

## Run each hour

Start a continuous 3,600-second clock before setup. Include loading, grouping, inspection, playback, the curator’s own checks and saving selections. Stop work at the cutoff. Log whole seconds under `prep`, `review` and `other` including waiting. Keep completed hours with zero selections. Never extend or scale a short session. Track independent judging time separately when estimating total costs.

Use the published loader unchanged in both hours. In `plain`, keep its usual listing. In `group`, group matching inventories within each task, showing the first entry with the other aliases accessible. Run this step on the clock without a warm cache. Feed the helper a local JSON array of recording directories relative to a read-only root, in loader order.

~~~sh
python3.11 -IB check.py group recordings < paths.json
~~~

Each output list contains the one-based positions sharing all relative filenames, lengths and SHA-256 file digests. Different inventories can show equivalent behavior. A separate steward compares all selected directories across curators and pools with a single private inventory map. Use the same integer for the same inventory everywhere, including aliases. Stop if an inventory occurs in both pools. No grouping information from this audit goes back to curators.

## Judge each selection

Mask curator, method, pool, time, loader labels, prior grades and inventory codes. Mix submissions under random codes. Give two independent human reviewers the goal, starting state, recording, target lesson and a masked comparison set. Each locks three binary judgments independently.

1. Does the recording demonstrate fulfillment of the whole request from the specified start?
2. Can a learner follow the relevant actions and verify the outcome?
3. Does it add an example beyond the frozen library and earlier accepted selections from this same hour? Compare behavior and outcomes even when files differ.

Use frozen submission order within an hour for duplicate checks. Resolve each earlier decision before the next comparison. On any disagreement a third independent reviewer scores all three questions blind to the first votes. Require two yes votes per criterion. Count an identical inventory at most once per hour. Compare different curators against the same baseline.

## Validate and interpret

Use positive integer codes throughout. Reviewers must have separate codes outside the curator roster. Add one object per selection in `examples`. This synthetic entry shows a disputed usefulness rating. The last three values in each vote follow the questions above, with 1 for yes.

~~~json
{"task":1,"recording":41,"inventory":8,"votes":[[101,1,1,1],[102,1,0,1],[103,1,1,1]]}
~~~

Give every selection its own recording alias code. Mark complete eligible pairs `eligible`. Other statuses are `not_independent`, `prior_exposure`, `protocol_deviation`, `missing_session`, `incomplete_review` and `withdrawn`. Exclude both slots for any such status. Retain the anonymous assignment only, zero the time fields and clear both example lists. For otherwise eligible pairs the program excludes both hours if either duration differs from 3,600 seconds. Check the roster against the frozen draw. Software cannot verify identity, blinding or actual elapsed time.

~~~sh
python3.11 -IB check.py analyze < scored.json
~~~

Keep recordings, allocations, votes and individual results private. Report one final aggregate. Outcomes require five independent complete pairs and all four orders. Compare accepted examples per paid or budgeted curator hour. The paired change subtracts plain from grouped for each curator. Retain losses and ties. Report rejection counts and fractions alongside yield. Rejections include duplicates. A fraction is undefined when nothing was selected. Report exclusions and flag any imbalance in surviving order counts. These descriptive results apply to this lab and workload.

OpenAI Codex helped prepare the protocol and synthetic checks.
