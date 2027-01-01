# Which browser runs deserve a second look?

Musa Emin Ozdem · ScienceToStartup · 1 January 2027

A curator sees a browser run that the automated verifier rejected. The score for the steps is high. Should someone watch it again?

In Microsoft’s [CUAVerifierBench](https://huggingface.co/datasets/microsoft/CUAVerifierBench/tree/c19eb323cd802add5c3d2840ff13044061364867), 27 rejected runs scored at least 0.8 for the steps. **On eight, every reviewer had approved both the outcome and the process before seeing the verifier’s assessment.** Once they saw it, all reviewers still disputed the rejection on four runs. Two panels split. On the other two, everyone agreed with the rejection.

Keep the first decision alongside the second. A review log that keeps only the last response would hide how often people changed their minds or disagreed.

If you need two examples of the *same* task, see the [separate comparison across six agents](pair-check/). Microsoft’s archive here supplies one run per task.

## What does a successful outcome leave out?

[Rosset and colleagues](https://arxiv.org/abs/2604.06240v1) report that Browserbase managed the external review of 106 Fara-7B runs on Online-Mind2Web. Reviewers saw the task, grading criteria and run. They independently judged whether the user’s goal was met and whether the steps were correct. They also gave a numerical score. They then saw the Universal Verifier’s assessment and recorded agreement or disagreement. The published files contain 103 runs with two reviews and three with three, for 215 records.

We required every reviewer to mark both items correct on the first reading. The last column substitutes an individual process score of at least 0.8 for the reviewer’s binary process judgment. Both rules still require a favorable outcome from each reviewer.

| Machine decision | Runs | All reviewers approved the outcome | All approved outcome and process | All approved outcome and scored process at least 0.8 |
|---|---:|---:|---:|---:|
| Pass | 15 | 11 | 10 | 8 |
| Reject, process score ≥ 0.8 | 27 | 10 | 8 | 9 |
| Reject, process score < 0.8 | 64 | 8 | 6 | 6 |

The [planned question](plan.md) concerned the first row. Requiring process approval excluded one more run after requiring unanimous outcome approval. The other four machine passes already lacked unanimous outcome approval. Among ten machine passes with a perfect machine process score, seven had unanimous approval on both binary judgments.

All 15 machine passes had exactly two reviews. On ten runs both reviewers accepted both dimensions, on three only one did, and on two neither did. Choosing one reviewer uniformly per run would accept 11.5 runs on average, ranging from ten to 13. Asking the other person only after an approval would take 26.5 reviews in total on average, including the initial 15. It would retain the same ten unanimous approvals as reading all 30 reviews. These are counts of archived judgments. We have no review times.

## Which rejections merit review?

The [additional analysis](extension.md) asks what a second reading could uncover among the 91 machine rejections. Fourteen had unanimous blind approval on both dimensions. The high-score group held eight. To compare review workloads, we used every possible random sample of the same size.

| Choice among the 91 rejections | Recorded approvals found, or random mean | Share of possible samples finding at least eight |
|---|---:|---:|
| All 27 with machine process score ≥ 0.8 | 8 | — |
| Any 27 runs, uniformly | 4.15 | 1.95% |
| Any 25 two-review runs and two three-review runs, uniformly | 4.36 | 2.56% |

The second random comparison matches the 56 individual reviews as well as the 27 runs. We used the exact hypergeometric distribution within each group and combined the two counts. The probabilities describe this archive under the two sampling rules. The comparison is exploratory.

The process score is a useful place to start looking here. Six more unanimously approved runs were below the threshold, and only one of those six panels unanimously disputed the rejection after disclosure. The other five split. Across all 14, the later record shows five panels unanimously disputing rejection, seven split and two agreeing with it. Ten of the 215 later responses are blank, all outside these 14 runs. The later item asks about agreement with the verifier. Readers did not grade a fresh run, and the study did not randomize whether they saw the assessment.

## How stable are the counts?

* Our 103 two-reader comparisons match the blind agreement rates in [Table 14](https://arxiv.org/pdf/2604.06240v1#page=31). They agree on outcome for 82 runs (79.6%), binary process for 75 (72.8%) and process score relative to 0.8 for 71 (68.9%). The source paper uses a median for task-level process scoring. Our individual approvals answer a different question.
* Keeping only two-review panels leaves the 15 machine passes unchanged. Of the other 88, seven of 25 above the process threshold and six of 63 below it had unanimous approval on both dimensions.
* Omitting one of 70 task-ID site prefixes at a time leaves nine or ten unanimously approved machine passes. Dropping all runs involving one reviewer code at a time leaves six to eight, from nine to 12 machine passes. There are only six codes. Either omission can remove the one additional process objection. The ranges vary in denominator.
* These are exact totals on a fixed set. For scale, under an independent-run sampling model, a 95% Wilson interval for 10 of 15 would span 42% to 85%. Shared websites and reviewers make that assumption questionable. The [tables](results.json) include the other reference intervals.

The source team collected these judgments for its own verifier study. They did not test our proposed selection rules. These decisions cannot tell us whether the recording is unique, what someone would learn from it or how many suitable demonstrations a curator could find in an hour.

## Reproduce the comparison

In this directory, use Python 3.11. The first two commands need only the standard library. They check the policy calculations against the grouped counts, then test small examples, error handling and the paper’s rates.

```sh
python3.11 -IBO counts.py
python3.11 -IBO test_browser.py
```

For a fresh source replay, install PyArrow in a disposable Python environment. The SQL test joins the public records independently in memory.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install pyarrow==27.0.0
.venv/bin/python -IBO counts.py --online
.venv/bin/python -IBO test_browser.py --online
```

[The reader](archive.py) checks the annotation file and [22 byte ranges](slices.json) against SHA-256 digests. It fetches 145,119 bytes of file payload per replay, including the 77,932-byte annotation file. It decodes only the task key, anonymous reviewer code, blind ratings, later outcome agreement and current verifier scores. It uses a temporary sparse file for each of the two original trajectory shards. A server that declines range requests stops the replay. No original screenshots, comments, task keys or reader codes are redistributed.

[Grouped frequencies](results.json) list panel size, the number approving and the number of runs with that combination. For a panel of size *n* with *k* approving one test, a random first review passes with probability *k/n*. Two distinct reviews pass with probability *k(k−1)/(n(n−1))*. A joint approval always comes from the same reader.

Microsoft Research AI Frontiers releases [CUAVerifierBench under MIT terms](https://huggingface.co/datasets/microsoft/CUAVerifierBench/blob/c19eb323cd802add5c3d2840ff13044061364867/README.md). Credit for the source study and judgments belongs to [Corby Rosset and colleagues](https://arxiv.org/abs/2604.06240v1), Browserbase and their reviewers. OpenAI Codex prepared this separate analysis, software, calculations and tests for Musa Emin Ozdem. No new reviewer took part in this analysis.
