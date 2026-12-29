# Choosing tasks for review

Open **Start.html** in a browser. You can move that single file anywhere. The comparison and practice exercise run offline. Only the source links need a connection.

## Use the review

- **One recording** compares two scores while counting distinct episode records. The score beside the actions gives 145 qualifying tasks. The published score gives 154. Nine tasks enter and none leave.
- **Two recordings** starts with the model labels that earn full credit beside the actions. The review list counts distinct records with published full credit. The total falls from 116 to 114. Five tasks enter and seven leave.
- **Minimum per task** changes the threshold while keeping the starting rule. Select **Set as start** in the table to change that rule. The review list always uses published scores and counts each recording once.
- **Inspect a task** shows all nine rows. Repeated letters identify matching episode records within the task. The metadata links open the pinned text files online. A line number and search term help locate each row if the browser skips the highlight.
- **Practice** always requires two distinct records with published full credit. Select an answer and choose **Check my decision**. The page keeps checked answers in memory until you start again or reload.

For keyboard use, Tab moves through the controls. The arrow keys change the minimum or a practice choice. Enter opens a link or submits a task ID. If your browser uses Enter to accept a suggested ID, press Enter again to open the task.

## Open a particular view

Append a fragment to the file name in the browser address bar.

| Fragment | View |
| --- | --- |
| `#one` | One recording, comparing the two scores |
| `#two` | Two recordings, comparing model labels beside the actions with distinct published successes |
| `#inspect/064/one` | Task 064 with one recording required |
| `#inspect/090/two` | Task 090 with two recordings required |
| `#inspect/089` | Task 089 with the current settings |
| `#practice` | Three practice decisions |

## Edit and test

Run these commands from the `explorer` directory. Edit the layout in `template.html` and the typography in `style.css`. The controls and explanations are in `app.js`. The counting rules are in `logic.js`. Rebuild **Start.html** after edits. Python uses only its standard library. Node.js runs the JavaScript tests.

```sh
python3 -B build.py
python3 -B test.py
node --check app.js
node --test test.js
```

The included `tasks.json` has one entry per task. Its nine positions follow the model order in `build.py`. The letters Z, P and F mean zero, partial and full credit. A partial score is strictly between zero and one. Both scores describe the selected episode, including when the collection selects a fresh run.

The builder reads [observations.csv](../data/observations.csv) to regenerate both `tasks.json` and `Start.html`. It groups matching records by the full `episode` fingerprint and assigns letters within each task. Different records can still show the same approach. The `episode_band` and `selected_band` columns supply the two credit categories. The `line` column gives the source line for each metadata link. Task IDs have gaps.

Project lead **Musa Emin Ozdem**. Code and analysis by **Codex**. Data from [WebArena-Pro, NeurIPS 2026 Generic Agent traces](https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/tree/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7).
