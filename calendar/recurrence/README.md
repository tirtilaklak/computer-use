# Which days will the event appear?

An event that repeats for three weeks can look identical to one that runs forever if you inspect only the first fortnight. The [table](controls.csv) pairs a stored limit with the actual occurrence times returned by selected Simple Calendar Pro methods. The samples are constructed. No calendar account is used.

## Check the dates

Run from this directory with Python 3.9 or later, curl and tar. The program supports Linux and macOS on x86-64 and ARM64. It downloads a pinned Java runtime, Kotlin compiler, Joda-Time and the application source into the directory you supply. It checks the files before using them. Keep the downloads and the compiled application fragments outside this distribution.

```sh
python3 -IB check_recurrence.py --private /tmp/recurrence-study --out /tmp/observed.csv
cmp controls.csv /tmp/observed.csv
python3 -IB check_recurrence.py --private /tmp/recurrence-study --out /tmp/offline.csv --offline
cmp controls.csv /tmp/offline.csv
```

The [program](check_recurrence.py) extracts the relevant code from [Simple Calendar Pro 6.22.2](https://github.com/SimpleMobileTools/Simple-Calendar/tree/f8959bcfd437adee2f89c2abb1272e680ed9c697). It supplies a small JVM environment for those methods. See the source for the line ranges, replacements for Android dependencies, input cases and assertions. It separately checks 16 boundary and exception cases. The main table has 24 rows.

The first two start dates are Monday 16 October and Sunday 22 October 2023. The clock stays in UTC. Each timed event lasts 30 minutes. Both the Daily setting and Weekly with all seven days selected produce the requested 15 starts and ends. The latter is a different pair of stored values. A residual mask on a Daily row is a synthetic control. Neither a finite prefix nor this isolated program can demonstrate that a particular screen interaction saves those values. The [checker test](../README.md) compares the stored fields independently.
