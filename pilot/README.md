# Which two runs would you show a learner?

Musa Emin Ozdem · ScienceToStartup · 30 December 2026 · CU-inventory-1.0

A teacher needs two recordings of an assistant doing the same task. The results table shows two passing entries. If both entries point to the same recording, the class will see one example twice.

[Join the voluntary Computer Use pilot](https://sciencetostartup.com/research/tools/computer-use/). Please take it once, on your own, before reading the design below. Only adults who select or review examples should participate. There is no payment. No one has to send a file.

## On-site return amendment · 30 December 2026

[Take part on the site](https://sciencetostartup.com/research/tools/participate/browser/) · [Study plan and privacy terms](https://sciencetostartup.com/research/tools/participate/protocol/) · [Withdraw a contribution](https://sciencetostartup.com/research/tools/participate/withdraw/)

CU-inventory-1.1 keeps the 1.0 tasks, list order within each schedule, random assignment, timing and score. Only the consent and return process changed. The new page asks separately before a response is sent. A volunteer may keep a local file and contribute nothing. No email is needed. Keep this cohort separate from any original 1.0 returns. The first 20 eligible voluntary responses through 31 January 2027 UTC are ordered by receipt time and stored key for exact ties. Exclude known repeats, software checks and withdrawals. The random session code allows withdrawal through 7 February UTC. Analysis starts after that window. The response store expires on 1 March UTC. Report group summaries only. These limits also apply to the seven [untimed exercises](https://sciencetostartup.com/research/tools/participate/), each analyzed separately.

The text and hashes below document the original 1.0 launch. The [check for the new page](verify_amendment.py) compares both display packets and the timing and decision code. Run it from the root with `python3 -IBO pilot/verify_amendment.py` after publication. OpenAI Codex prepared the amendment and software checks for Musa Emin Ozdem.

## What changes on screen

A shortlist contains four entries from one WebArena-Pro task. Each shows whether the entry earned full credit under the published outcome. One display also shows a short identifier. Equal identifiers within a list mean the folders had the same [file inventory](../docs/method.md). Two different inventories may still show very similar behavior.

Pick two distinct full-credit recordings. Choose **No pair** when none qualify or **Unsure** when the information falls short. Each decision has a 20-second limit. The response clock runs while the list is open, including in a background tab. Breaks between lists do not count.

The page assigns two six-list blocks. It randomizes which task set comes first and which display comes first, with four equally likely orders. Each person sees each task once. The lists deliberately include duplicate entries and cases with no qualifying pair. All twelve tasks are outside the 106 tasks represented in the [236-episode sample](../followup/sample.csv). The selection also excludes examples used in the follow-up and records known to have been inspected earlier.

## What counts as a better decision

On each display, divide the number of correct decisions before the deadline by six. A valid pair or a correct **No pair** earns one point. A wrong choice, **Unsure** or timeout earns zero. Record uncertainty and timeouts separately. The scores alone can leave the right answer unknowable. This comparison tests whether the information helps under a deadline. It cannot rank people by their judgment.

For each returned session, subtract the percentage correct with scores alone from the percentage correct with identifiers. Average those differences with equal weight per session. Review the four orders separately for practice effects and imbalance. Report invalid pairs, duplicate selections, below-full selections, pairs chosen when none qualified, and valid lists missed. Some errors overlap. Separate time spent deciding from time spent preparing an inventory.

Use complete, consented CU-inventory-1.0 files returned voluntarily. Check the case sequence, time limits and action format. Exclude software tests, withdrawals and repeat files. Keep the earliest valid voluntary return for a known repeat participant. Session codes alone cannot verify unique people. The page does not track starts, early exits or files kept by volunteers. Email reveals the sender’s address. Keep contact information separate from decisions. Report group summaries only.

The first descriptive analysis will cover up to the first 20 eligible sessions received through 31 January 2027 UTC, ordered by receipt time. This is a feasibility limit. It gives no assurance of statistical power. With no eligible returns, report no estimate. Keep any later returns separate. This pilot has no threshold for declaring a benefit. It cannot establish that a recording fulfills the original request, improves a lesson or saves time in someone’s usual workflow.

## A second question needs different evidence

Did the assistant actually fulfill the request? In a separate [two-reader review](../followup/README.md#two-reader-review-protocol), 118 episodes with a changed score each have a stable comparison. Reviewers need the request and enough browser evidence to judge the outcome. Each works independently without the published score. Missing evidence can leave a case unclear. Neither the timed choices nor a reviewer’s expression of interest supplies a verdict. The [cross-study protocol](https://sciencetostartup.com/research/tools/field-trial/) describes a future comparison between reviewers.

## Verify the launch

Recruitment opened on 30 December 2026 at 17:28 UTC. This design note was added after launch, before any returned session was scored. It is an exploratory plan without formal registration. OpenAI Codex agents prepared the interface, design and software checks for Musa Emin Ozdem.

The pilot uses [the pinned Computer Use analysis](https://github.com/tirtilaklak/computer-use/tree/d1b1c096a10f2e99ed51df3c53596d5bf9c92cb0) and [this trace release](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7). To check a copy of the launch page without starting a session, run the following from the repository root.

```sh
curl -fsSL -H 'Accept: text/html' https://sciencetostartup.com/research/tools/computer-use/pilot/ -o pilot-page.html
python3 -IB pilot/verify_page.py pilot-page.html
```

The checker parses the display data without running the page. A later revision will have a different digest. These hashes identify the launch files. The assignment key and scoring materials stay private during collection. Hashes alone cannot establish whether a hidden answer is correct.

| Launch file | SHA-256 |
|---|---|
| Page | `ecb956ca3006f1de104b11bba5186f7641d33db632ad0134ff3526b993236a1d` |
| Assignment key | `a063aaf8d88130b43a5a9e8449a4b2456ce7285edbee6dcc317e20634b9bfc4c` |
| Scorer | `8d036e0ee55c62b8a38515961bbaa4c7c4bc2e817283af1597c611e1e6dd3f19` |
| Assignment builder | `d046f7f6fe69c1d3692189475f7da22f9dbdac3e59f12bca3e43fbdadeb97a4e` |
