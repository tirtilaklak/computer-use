# Reproduce the audit

## Offline replay from the repository root

```sh
# Python 3.9 or later, standard library only.
python3 -IB verify.py
python3 -IBO -m unittest discover -s tests -v
```

## Optional source checks with curl

```sh
# Keep downloads outside the checkout. Use the same shell for later commands.
cache=$(mktemp -d)
printf '%s\n' "$cache"

# Fetch the pinned indexes, inventory and three score pairs (about 15 MB).
python3 -IB verify.py --inputs "$cache/inputs" --subset sample --online

# Check 349 corrected pairs, 350 receipts and 35 target evaluations (about 144 MB total).
python3 -IB verify.py --inputs "$cache/inputs" --subset changes --targets "$cache/targets" --online

# Rebuild observations.csv from all 2,700 pairs in a temporary directory (about 160 MB total).
python3 -IB verify.py --inputs "$cache/inputs" --targets "$cache/targets" --online
```

## Repeat with the complete cache offline

```sh
python3 -IBO verify.py --inputs "$cache/inputs" --targets "$cache/targets"
REPLAY_INPUTS="$cache/inputs" python3 -IBO -m unittest discover -s tests -v
```

## Optional additional transfers

```sh
# Compare the members of seven episode pairs directly. Each run downloads another 193 MB.
python3 -IB verify.py --inputs "$cache/inputs" --online --witness

# Use 349 cached task scores and fetch another 2,351 task_info.json records (about 898 MB).
python3 -B audit/taskinfo.py "$cache/inputs" "$(mktemp -d)"
```
