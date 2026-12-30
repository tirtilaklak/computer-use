# Does grouping recordings save a curator time?

Musa Emin Ozdem · ScienceToStartup · 30 December 2026

A curator who spends ten minutes finding duplicate recordings has fifty minutes left to inspect examples. A lab can measure whether that trade pays off by counting the examples independent reviewers accept after each full hour. Each of eight curators uses the ordinary loader for one hour and the same loader with exact inventory grouping for another.

The [protocol](protocol.md) sets the comparison and the reporting rules. The tools below freeze assignments and record full hours offline. Use them with recordings your team has permission to review. Nothing in this packet establishes a human result.

## What would a full review cover?

In the [WebArena-Pro GenericAgent release](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7), counting each distinct episode inventory once per task removes 211 repeated entries out of 2,700. How much of the recorded work do they contain?

| Across 300 tasks | All labels | Once per inventory | Repeated |
|---|---:|---:|---:|
| Recordings listed | 2,700 | 2,489 | 211 |
| Recorded agent steps | 88,695 | 81,402 | 7,293 |
| Episode files | 197,877 | 181,814 | 16,063 |
| Episode bytes | 52,139,578,639 | 48,553,787,385 | 3,585,791,254 |

Run `python3.11 -IB workload.py` with internet access to verify the source hashes and [totals](workload.json). The script reads metadata and file inventories. It matches relative file names, sizes and SHA-256 digests within each task. A curator who inspected every step once per label would encounter 8.22% of those steps a second time. A curator might skip a long failure on sight, or need to inspect two short successes closely. Only recorded work hours can show whether grouping pays for itself. All 300 tasks have already figured in the analysis. Use a separate, unseen workload with repeated recordings for the primary field test.

## Where we can test the cost of grouping

The [MiniWoB++ archive](https://huggingface.co/datasets/gavinlaw/judge-audit-rl-miniwob-qwen3vl4b-rollouts/tree/33a8d3f62049a51fd0d78e2e3bfb598fd1bfd3e0/screen-110000) lists four model runs from each seeded page. An exploratory match using its index produced two pools of 80 tasks each. Every pool contains 320 entries across ten page types. The recorded agent took 625 steps in one pool and 623 in the other. We used step counts as a rough measure of workload. They do not measure how long a curator spends reviewing a task.

All 640 entries have different recorded runtimes. The [source description](https://huggingface.co/datasets/gavinlaw/judge-audit-rl-miniwob-qwen3vl4b-rollouts/blob/33a8d3f62049a51fd0d78e2e3bfb598fd1bfd3e0/README.md) says the episode files include runtime. If the files preserve those differences, the grouping step will find no exact matches. That makes this a candidate negative control for the cost of checking. A team interested in savings where duplicates are common should run a separate comparison on a suitable collection.

We checked the index only. The lab still needs to verify the actual files and its rights to use them. Eight positions are reserved in a private draw. None is evidence of recruitment.

## Run an independent comparison

Use Python 3.11 in a local macOS or Linux terminal. Start in this directory. Run the synthetic checks before using study files.

~~~sh
python3.11 -B -m unittest discover
umask 077
mkdir -m 700 ../lab
~~~

Keep the lab folder private and off shared drives. Assign a steward to handle the codes and a separate observer to operate the clock. The curator uses the lab’s normal viewer. The software has no network calls. Keep the key linking people to codes outside the study folder.

### 1. Check access and freeze the design

Confirm the source revision and any permissions needed for the recordings, software and material on screen. Check that those terms cover local copies and display to curators and independent judges. Record who can access each copy and when to delete it. Keep attribution and license notices. Stop if any rights remain unclear or a recording would expose personal information, credentials or restricted content.

Apply the [pre-session checks](protocol.md#before-anyone-sees-a-task). Record consent and the withdrawal process separately. Save the study settings in a private `plan.md` and use the same viewer build for both hours. Test playback on unrelated tasks. Check that each pool can fill an hour.

For a **new study**, create `roster.json` in the lab folder. The following fictional example shows one pair. Supply as many matched families as the job needs.

~~~json
[
  {"task":"x1","family":"x","match":"m1","domain":"navigation","difficulty":"short",
   "start":"fresh","burden":"low","paths":["x/run1","x/run2"],"steps":7},
  {"task":"y1","family":"y","match":"m1","domain":"navigation","difficulty":"short",
   "start":"fresh","burden":"low","paths":["y/run1","y/run2"],"steps":8}
]
~~~

Each task has a unique code. Keep variations of a page or request under one family code. A match joins two different families. Give each family the same number of tasks in every combination of domain, difficulty, start, expected duplicate burden and recording count. Supply all paths relative to a read-only root in loader order. Use simple letters, digits, underscores, periods and hyphens for codes and path components. Use total agent steps across a task’s entries for `steps`.

Within each combination the script pairs tasks by step total, breaking ties by task code. It puts each family in a single pool. Starting with the largest difference in steps, it assigns the heavier family to the lighter pool and resolves ties at random. It shuffles pair order and draws the four method and pool sequences once per block of four positions.

The following example reserves eight budgeted pairs of hours with a 900-second break. Use `paid` only for paid hours. Run the draw once. Keep the printed digest separately with the original plan. **Skip the draw if a steward has already supplied a freeze.**

~~~sh
python3.11 -B field.py freeze ../lab/roster.json ../lab/draw budgeted 900 ../lab/plan.md
~~~

### 2. Audit the recordings

In the examples below set `LOCK` to the saved draw digest. Set `ROOT` to the steward’s authorized, read-only recording directory. Use a separate machine or copy to avoid warming the curator’s cache.

~~~sh
python3.11 -B field.py verify ../lab/draw "$LOCK" ../lab/plan.md
python3.11 -B field.py audit ../lab/draw "$LOCK" ../lab/plan.md "$ROOT" --authorized
~~~

The audit reads every file under the listed directories and stops if one inventory occurs in both pools. A steward must also check related tasks, aliases and starting conditions by hand. The software cannot infer these from filenames. Keep the audit map private. Save its printed digest separately as `AUDIT`. The map assigns recording numbers in frozen table order and inventory numbers across both pools.

### 3. Time each period

The steward prepares one period at a time in a fresh workspace. Here are the commands for the first position and first period. Keep the staged file sealed until the clock starts. Use a different destination for each period.

~~~sh
python3.11 -B field.py stage ../lab/draw "$LOCK" "$AUDIT" 1 1 ../lab/period.json
python3.11 -B field.py clock ../lab/draw "$LOCK" "$AUDIT" ../lab/sessions 1 1
~~~

The observer presses Enter before setup begins. In a separate terminal, build the listing on the clock. Set `COLD` to the fresh read-only copy on the curator’s machine.

~~~sh
python3.11 -B listing.py ../lab/period.json "$COLD" ../lab/listing.json
~~~

The resulting JSON gives the task number and the first recording in each entry. Grouped entries retain the other paths in `aliases`. The viewer must expose those alternatives. Plain entries preserve the loader’s original sequence. The listing helper does not play recordings. Keep the viewer, hardware and instructions identical. Save selections in submission order by task and recording number.

The observer presses **p** during setup or grouping, **r** during inspection and saving, and **o** for other time including waits. The clock begins in preparation. It runs continuously. Pressing **q** ends an incomplete attempt. Stop work at the signal. A completed hour with zero selections still counts.

The timer samples elapsed time at least twice a second under normal conditions. It refuses a gap over three seconds or a wall clock discrepancy over one second. It rounds phase durations to whole seconds by giving leftover seconds to the largest remainders. Neither an interruption nor a short attempt earns a completed hour. A terminal cannot prove someone worked throughout. The observer must document any deviations and enforce the fixed break. The software checks its minimum length.

Repeat for period 2 after the break. Keep both logs private. They contain clock readings and phase changes. The command below returns phase totals only after validating both full hours and their order.

~~~sh
python3.11 -B field.py times ../lab/draw "$LOCK" "$AUDIT" ../lab/sessions 1
~~~

### 4. Review and report

Copy `allocation.json` to a separate `scored.json`. Add the validated times and record each selection with the matching inventory code from the audit. Follow the [masked adjudication procedure](protocol.md#judge-each-selection). Two reviewers answer all three questions separately. A third scores all three only if the first two disagree. Keep judging time separate. Clear both periods of excluded pairs. Follow the withdrawal and deletion terms for all working files and backups.

After the withdrawal deadline, run the final check once. It compares every assignment with the original draw and every eligible pair with its timing records. It verifies each selection against the inventory map before calling the original analysis.

~~~sh
python3.11 -B field.py analyze ../lab/draw "$LOCK" "$AUDIT" ../lab/sessions ../lab/scored.json
~~~

Keep individual records private. Release only the protocol’s aggregate. With fewer than five complete independent pairs or a missing sequence, withhold the effects. Report the incomplete study and the reason. Keep this comparison separate from the short volunteer exercises.

OpenAI Codex prepared the software and exploratory metadata comparison for Musa Emin Ozdem. The original archive remains with its publisher.
