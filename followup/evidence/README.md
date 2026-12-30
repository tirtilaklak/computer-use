# What can a reviewer actually see?

Musa Emin Ozdem · ScienceToStartup · 30 December 2026

A reviewer needs the request the assistant received and evidence of what happened next. Some jobs end with a reply. Others end with a change inside an application. Requiring a final message would keep both recordings in just **7 of the 118 matched pairs** in the [review sample](../README.md#two-reader-review-protocol).

| Source check | Changed score | Stable comparison | Total |
|---|---:|---:|---:|
| Recorded request and final screen located and verified | 118 | 118 | 236 |
| Published description appears at the start of the request | 118 | 112 | 230 |
| Final message action corroborated in the action file | 36 | 9 | 45 |

Only one recording in 31 pairs had a corroborated final message action. Neither recording had one in 80 pairs. A missing final message leaves open the possibility of an earlier reply or an action that needed no reply. The 45 matches establish what the assistant tried to send. They cannot establish delivery, accuracy or task completion.

## Which request should a reviewer use?

Use the recorded text. In 230 episodes, the published description was a prefix of a longer request. In six episodes across four tasks, even the beginning differed from the published wording. This check measures text differences. It cannot tell whether they changed the meaning.

Of the 106 tasks, 50 had multiple sampled recordings. The request varied across recordings for 48 of those 50. Masking only the numeric ports in web addresses removed every within-task difference. Counting exact request strings separately within each task gave 205 versions before masking and 106 afterward. This diagnostic does not establish that different addresses led to equivalent application states.

## Reproduce the checks

Run from the repository root with Python 3.9 or later. The first two commands check the sample, the arithmetic and synthetic examples offline. The full replay requires curl and network access. It reads the public indexes and selected archive ranges, roughly 110 MB in total.

```sh
python3 -IBO followup/evidence/screen.py
python3 -IBO tests/test_evidence.py
python3 -IBO followup/evidence/screen.py --online
```

The [source check](screen.py) verifies [21 configuration files](configs.json) from the [task release](https://huggingface.co/datasets/WebArena-Pro/WebArena-Pro/tree/f3397d2a196aa34b4936772dc52a84fbec75d31a/configs). It checks each sample entry against the [GenericAgent inventory](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7), verifies member names, lengths and SHA-256 hashes, and reads the selected bytes in memory. It never loads serialized objects or runs recorded actions.

* **Request.** The entire decompressed goal must match one fixed layout with a single length-checked UTF-8 text field. The comparison uses the configuration for the same task ID. Use `--goals-only` to repeat just the request diversity check online.
* **Screen.** The last numbered screenshot must match its inventory entry and carry the PNG signature. This checks the file. A reviewer still needs to inspect the image and determine what it shows.
* **Action.** Logged steps must run from zero to the last action without gaps. A final send-message call must appear in full at least twice in the log and agree with the final step entry, which can abbreviate the call. The same complete call must occur exactly once as a length-delimited byte string in the corresponding action file.

The [aggregate results](counts.json) cover the selected sample only. No reviewer decisions enter this analysis. Keep raw evidence private pending permission, redaction and a separate review for identifying details, grade clues and missing state evidence. The timed curation pilot is a separate exercise.

OpenAI Codex prepared this source check for Musa Emin Ozdem.
