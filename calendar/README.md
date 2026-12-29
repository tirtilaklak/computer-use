# Checking when an AndroidWorld calendar series ends

[SimpleCalendarAddRepeatingEvent](https://github.com/google-research/android_world/blob/55ddaf5edc6f6c25673aed343907d5b9dca66f84/android_world/task_evals/single/calendar/calendar.py#L221-L261) asks for an event that repeats forever. The [inherited comparison](https://github.com/google-research/android_world/blob/55ddaf5edc6f6c25673aed343907d5b9dca66f84/android_world/task_evals/single/calendar/calendar.py#L108-L120) checks the interval and weekday rule but omits the end condition. In [Simple Calendar Pro 6.22.2](https://github.com/SimpleMobileTools/Simple-Calendar/blob/f8959bcfd437adee2f89c2abb1272e680ed9c697/app/src/main/kotlin/com/simplemobiletools/calendar/pro/dialogs/RepeatLimitTypePickerDialog.kt#L54-L110), zero means forever, a negative number limits the count and a positive timestamp sets a last date.

[The proposed patch](repeat-limit.patch) adds `repeat_limit` for this task alone. The ordinary addition tasks retain their two existing recurrence fields. The shared SQLite comparator stays unchanged.

## Run the check

Use Python 3.11 and Git. Run from this directory. The first command creates a new source directory and a new output directory. Choose unused paths. It downloads 15 files at the pinned AndroidWorld revision, checks the SHA-256 digest of each and applies the patch to a temporary copy. It never modifies the source directory.

```sh
python3.11 -IBS replay.py --fetch sources --out results --check reference
python3.11 -IBS verify.py --sources sources
```

For an offline run, replace `--fetch sources` with `--sources sources`. A checkout at the [pinned commit](https://github.com/google-research/android_world/tree/55ddaf5edc6f6c25673aed343907d5b9dca66f84) also works. Keep LF line endings. To compare with a separately generated Kotlin file, supply its path.

```sh
python3.11 -IBS verify.py --sources sources --native recurrence/controls.csv
```

The [Kotlin check](recurrence/README.md) matches each case ID and all five schedule fields against [stored.csv](reference/stored.csv). It compares the observed sequence of UTC start and end times with [explicit dates](fixtures.py) and separately requires an open limit. The result must agree with the intended decision in every schedule case. The command checks the supplied CSV. It does not compile or run Kotlin.

## Read the results

[Scores](reference/scores.csv) use 1 for acceptance and 0 for rejection. [Rows](reference/rows.jsonl) preserve the generated target, a digest of the goal, every synthetic row before and after, and both verdicts. The two starts are Monday 16 and Sunday 22 October 2023 at 09:00 UTC. Each requested occurrence lasts 30 minutes. The window includes day 0 through day 14.

| Designed cases | Count | Original | Proposed |
|---|---:|---|---|
| Correct ordinary schedules, including unrelated finite background events | 6 | Accept | Accept |
| Otherwise matching series with a count or end date | 10 | Accept | Reject |
| All seven days selected on a weekly series, or a daily series carrying a weekday bit | 4 | Reject | Reject |
| Other mistakes and integrity controls | 24 | Reject | Reject |

Four of the ten finite series end on day 21. Their starts and ends match every requested occurrence in the window. Checking only those dates would miss the mistake. The four alternative encodings produce the requested times in the extracted app logic. The patch leaves their treatment open. For the daily rows carrying a weekday bit, the database input is constructed. A live editor path that produces it has not been demonstrated.

## Scope of the test

* Thirteen complete Python modules load from verified bytes, including the original task, reference generator, [SQLite reader](https://github.com/google-research/android_world/blob/55ddaf5edc6f6c25673aed343907d5b9dca66f84/android_world/task_evals/utils/sqlite_utils.py#L40-L99), schema, test database helper, text matcher and [addition checks](https://github.com/google-research/android_world/blob/55ddaf5edc6f6c25673aed343907d5b9dca66f84/android_world/task_evals/common_validators/sqlite_validators.py#L149-L192). The second pass changes only the task module. Both the original file and the patched result have pinned hashes.
* The harness fixes the base event, frequency choice and number of random distractors. It sets explicit background rows where needed, uses the upstream schema and inserts synthetic events locally. It supplies a local `pull_file` context and captures the starting rows with `list_rows`. It calls the actual `is_successful` method on each resulting database. Both passes must agree on all inputs. Device setup and package initializers are skipped. The main run uses standard logging and import placeholders for Android interfaces, snapshots, setup and ADB.
* This tests a scorer on selected inputs. It measures neither the frequency of these mistakes nor how an agent would respond. There was no device, app session, account, agent rollout, historical regrade or benchmark score correction. The patch leaves exception dates, event type, time zones and other recurrence representations outside its scope.

## Additional tests

`verify.py` runs six focused unit tests using a mocked row list, separately from the SQLite checks. The original fails four subtests covering a count and a date for daily and weekly series. The proposed version passes all six tests. The verifier also rejects changes to input digests, patch bytes, patched code or recorded outputs. For the existing upstream calendar and SQLite validator tests, install Abseil in a disposable environment. These 29 tests use their own mocks. The wrapper replaces device clock setup and supplies the import placeholders described above.

```sh
python3.11 -m venv test-env
test-env/bin/python -m pip install absl-py==2.1.0
test-env/bin/python -IB upstream_checks.py --sources sources
```

For a full AndroidWorld development environment, copy [upstream_repeat_limit_test.py](upstream_repeat_limit_test.py) into its calendar test directory. Run that file with the project's test runner before and after applying the patch in a disposable checkout. The focused module run here did not install AndroidWorld's complete dependency tree or run the full project suite.

The patch contains context from the AndroidWorld authors' code, distributed under [Apache 2.0](LICENSE.android_world). It is a proposal. The repository's [contribution guidelines](https://github.com/google-research/android_world/blob/55ddaf5edc6f6c25673aed343907d5b9dca66f84/CONTRIBUTING.md#L6-L24) describe their process for accepting changes.
