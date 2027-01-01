# Can another archive supply two examples per task?

Musa Emin Ozdem · ScienceToStartup · 1 January 2027

A teacher needs two successful runs of the same browser task. In [OSReward’s full test release](https://huggingface.co/datasets/OS-Copilot/OSReward/tree/60dbd2896b0b04b0bdad4262f50705eca62cf955), 98 of 166 web recordings have a human success label. **No web task ID has a second recording.** A high pass count cannot supply the missing pairs.

We grouped by platform and task ID before comparing the human labels. A distinct agent means a different value of the archive’s agent field. It says nothing about independence, software lineage or whether two demonstrations teach different approaches.

| Platform | Recordings | Task IDs | IDs with two or more runs | IDs with a success | IDs with two or more successes | IDs with successes from two or more agents |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Web | 166 | 166 | 0 | 98 | 0 | 0 |
| Mobile | 256 | 111 | 86 | 50 | 18 | 18 |
| Ubuntu | 585 | 367 | 138 | 216 | 35 | 34 |
| Windows | 12 | 12 | 0 | 4 | 0 | 0 |

One Ubuntu task qualified with two successful recordings but fell out when the teacher required two agent labels. This is a property of the selected archive. Different task IDs can still describe similar work. No inference about the original agents’ success probabilities follows.

[Sun and colleagues](https://arxiv.org/abs/2607.28609) describe how the labels were collected. The [release](https://huggingface.co/datasets/OS-Copilot/OSReward/blob/60dbd2896b0b04b0bdad4262f50705eca62cf955/README.md) contains binary outcomes. It does not supply the two WebJudge verdicts used in the earlier experiment. The web portion cannot reproduce the ranking comparison. A study on Mobile or Ubuntu would ask a different question. No part of the release times a curator.

## Reproduce

Run the [offline check](test_archive.py) in this folder with Python 3.11. It verifies the [reported totals](web-result.txt) and nesting. The online calculation reads only five columns from the 36 full test shards. It checks the 1,019 unique trace IDs, 656 task IDs, 440 successes, 579 failures and four platform counts against the [release summary](https://huggingface.co/datasets/OS-Copilot/OSReward/blob/60dbd2896b0b04b0bdad4262f50705eca62cf955/release_stats.json). It excludes the overlapping hard subset. No screenshots are decoded or redistributed.

~~~sh
python3.11 -IBO test_archive.py
python3.11 -m venv .venv
.venv/bin/python -m pip install pyarrow==27.0.0 requests==2.33.1
.venv/bin/python -IBO web_label.py | diff -u web-result.txt -
~~~

We checked the SHA-256 of the ordered selected columns. This digest covers the data used here, not the full image archive. The server must support byte ranges.

This is an exploratory analysis of existing ratings. GPT-6.2 Sol identified the archive. OpenAI Codex prepared the calculations and text. No new volunteers took part in this comparison.
