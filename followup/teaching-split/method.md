# How many rows must change sides?

Each of the 425 families has two negative examples and zero, one or two retained positives. The 523 positives would fill 425 families with one each and leave 98 second copies. At the other extreme, 261 families could take two and one could take one. Both allocations fit the margins. The actual count is 203 families with two, 117 with one and 105 with none.

In [families.csv](families.csv), the four positions give the file for AA, AB, BA and BB, with the instruction first. M means Main, S means Simple and a dash means the positive was omitted. We use the lexicographically smaller of the pattern and its reverse, since exchanging A and B reverses the four positions. The program requires unique item IDs, exactly two reciprocal swaps per family and at most one positive per recording. A second program joins the records directly on instruction and recording IDs.

## Two checks on the minimum

Let a family have *n* items, *m* of them originally in Main. Select entire families for the new 605-item test. There are only three family sizes. For each feasible count at each size, take families with the most Main items first. An exchange within a size cannot improve that choice. [All reported optima](reassignment.csv) give priority to retaining Main items, then to including more complete families. Ties within a size use the SHA-256 digest of the smaller sibling ID. This tie break is deterministic.

**Keep just file sizes.** If the test keeps *K* original Main items then twice *K* minus 605 equals the sum of 2*m* − *n* over the selected families. Counting every positive contribution and no negative ones gives an upper limit of 221. So at most 413 can stay. Taking 32 two-row, 43 three-row and 103 four-row families attains 413. That leaves 605 − 413 = 192 to exchange each way. The test would have 249 positives.

**Also keep class counts.** The test needs 318 negatives. With two per family, that fixes the family count at 159. Give each selected family two Main items for the bound, then add every positive excess above two across the entire collection. The upper limit becomes 318 + 34 + 2 × 8 + 7 = 375. Choosing eight two-row, 15 three-row and 136 four-row families reaches it and keeps 287 positives. Hence 230 items must move each way. Nine size combinations tie at the maximum. The program uses the one with the most complete test families.

These bounds address this particular teaching policy and source release. They do not preserve application frequency, step counts, error types or original difficulty. Using the assignment for a new evaluation would require separate checks for those changes.

## An exchange limit

This sensitivity check was added after the original analysis. Let *d* be the maximum number of items that can move **each way**. Let *P* be the number of positives in the new test and *F* its family count. Every family has two negatives, so *P* = 605 − 2*F* must be odd. The bound above gives *K* ≤ 2*F* + 57 = 662 − *P*. At most *d* exchanges means *K* ≥ 605 − *d*. Combining the two limits gives *P* ≤ *d* + 57.

For each even *d* from 192 to 230 the enumeration attains the limit. For odd budgets between them the largest feasible odd *P* is one below that limit. At each budget we maximize *P* up to 287, keep as many Main items as possible, then favor complete families. The original tie break within each size still applies. The offline test rebuilds the assignments for all 39 budgets and recounts the labels, moves and family separation. These are properties of the metadata. A curator still needs to check content and difficulty.

### An assignment you can check by hand

At 200 exchanges per side, take 24 two-item families, 43 three-item families and 107 four-item families. Within each size take the families with the most Main items first. The [source counts](families.csv) are enough to check the construction.

| Items per family | Families selected by original Main count | Items | Positives | Original Main items retained |
|---|---|---:|---:|---:|
| 2 | 24 with two | 48 | 0 | 48 |
| 3 | 7 with three, 36 with two | 129 | 43 | 93 |
| 4 | 8 with four, 34 with three, 65 with two | 428 | 214 | 264 |
| Total | 174 whole families | 605 | 257 | 405 |

Exactly 200 Main items leave and 200 Simple items enter. This establishes attainment at 200. The same assignment works at 201 because the next feasible class count is 259.

One construction covers every limit in the table. Start at 192 with 32, 43 and 103 families of the three sizes, again taking the most Main items first. For each extra pair of exchanges, replace two two-item families with one four-item family until the two-item families run out. That takes 16 steps. For up to three more steps, replace four three-item families with three four-item families. Each step trades two retained Main items for two more positives at fixed test size. The program can select another optimum because it favors complete families when counts tie.
