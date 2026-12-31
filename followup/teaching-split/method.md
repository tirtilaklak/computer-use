# How many rows must change sides?

Each of the 425 families has two negative examples and zero, one or two retained positives. The 523 positives would fill 425 families with one each and leave 98 second copies. At the other extreme, 261 families could take two and one could take one. Both allocations fit the margins. The actual count is 203 families with two, 117 with one and 105 with none.

In [families.csv](families.csv), the four positions give the file for AA, AB, BA and BB, with the instruction first. M means Main, S means Simple and a dash means the positive was omitted. We use the lexicographically smaller of the pattern and its reverse, since exchanging A and B reverses the four positions. The program requires unique item IDs, exactly two reciprocal swaps per family and at most one positive per recording. A second program joins the records directly on instruction and recording IDs.

## Two checks on the minimum

Let a family have *n* items, *m* of them originally in Main. Select entire families for the new 605-item test. There are only three family sizes. For each feasible count at each size, take families with the most Main items first. An exchange within a size cannot improve that choice. [All reported optima](reassignment.csv) give priority to retaining Main items, then to including more complete families. Ties within a size use the SHA-256 digest of the smaller sibling ID. This tie break is deterministic.

**Keep just file sizes.** If the test keeps *K* original Main items then twice *K* minus 605 equals the sum of 2*m* − *n* over the selected families. Counting every positive contribution and no negative ones gives an upper limit of 221. So at most 413 can stay. Taking 32 two-row, 43 three-row and 103 four-row families attains 413. That leaves 605 − 413 = 192 to exchange each way. The test would have 249 positives.

**Also keep class counts.** The test needs 318 negatives. With two per family, that fixes the family count at 159. Give each selected family two Main items for the bound, then add every positive excess above two across the entire collection. The upper limit becomes 318 + 34 + 2 × 8 + 7 = 375. Choosing eight two-row, 15 three-row and 136 four-row families reaches it and keeps 287 positives. Hence 230 items must move each way. Nine size combinations tie at the maximum. The program uses the one with the most complete test families.

These bounds address this particular teaching policy and source release. They do not preserve application frequency, step counts, error types or original difficulty. Using the assignment for a new evaluation would require separate checks for those changes.
