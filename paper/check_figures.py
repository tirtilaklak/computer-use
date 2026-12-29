"""Small, independent recount for each figure. Run with Python 3 from any directory."""
import csv
from pathlib import Path

data = Path(__file__).resolve().parents[1] / 'data'
with (data / 'observations.csv').open(newline='', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))
if len(rows) != 2700 or len({(r['task'], r['model']) for r in rows}) != 2700:
    raise ValueError('Missing or repeated label')


def full(which, unit):
    return {(r['task'], r[unit]) for r in rows if r[which + '_band'] == 'full'}


def qualifying(pairs, k):
    return {task for task, _ in pairs if sum(t == task for t, _ in pairs) >= k}


def check(actual, expected):
    if actual != expected:
        raise ValueError((actual, expected))
    print(actual)


a = full('episode', 'episode')
b = full('selected', 'episode')
before, after = qualifying(a, 1), qualifying(b, 1)
print('Fig 1. Before, after, new tasks, records added there, added elsewhere, removed')
new = after - before
here = [(t, g) for t, g in b - a if t in new]
check((len(before), len(after), len(new), len(here), len(b-a)-len(here), len(a-b)),
      (145, 154, 9, 27, 15, 1))
check(sorted(map(int, new)), [41, 64, 65, 68, 77, 94, 95, 169, 214])

print('Fig 2. Top left, top right, bottom left, bottom right. Enter and leave by arrow.')
tl, tr, bl, br = (qualifying(pairs, 2) for pairs in
                  (full('episode', 'model'), a, full('selected', 'model'), b))
check(list(map(len, (tl, tr, bl, br))), [116, 107, 121, 114])
check([(len(y-x), len(x-y)) for x, y in [(tl,tr), (bl,br), (tl,bl), (tr,br)]],
      [(0,9), (0,7), (5,0), (7,0)])
check(sorted(map(int, bl-br)), [90,131,152,228,235,240,257])

print('Fig 3. Correction sequence and score bands. Dates require the source receipts.')
r, = [r for r in rows if '>' in r['folders']]
check([r[k] for k in ('task','model','folders','episode_band','interim_band','selected_band')],
      ['73','gemma-4-26b-a4b-it','2>1','zero','full','full'])
