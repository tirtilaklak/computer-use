"""Independent row-level check of the family-table calculation."""
import argparse
import csv
import io
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as audit


def fixture(patterns):
    rows = []
    for n,pattern in enumerate(patterns):
        for p,side in enumerate(pattern):
            if side == '-':
                continue
            i,j = divmod(p,2)
            rows.append((side,dict(instruction_id=f'{n}:{i}',steps_id=f'{n}:{j}',
                                   trajectory_id=f'{n}:{p}',label='positive' if i==j else 'negative')))
    return rows


def reference(rows):
    """Work from recording and instruction IDs directly, without matrix positions."""
    def lesson(r):
        return (r['instruction_id'],r['steps_id'])
    peer = {i:j for i,j in map(lesson,[r for _,r in rows]) if i!=j}
    result = []
    for target in ('MS','M','S'):
        keep = [lesson(r) for f,r in rows if f in target]
        others = [lesson(r) for f,r in rows if f not in target]
        instructions={i for i,j in others}
        recordings={j for i,j in others}
        both=instructions|recordings
        for rule in (['all'] if target=='MS' else ['all','recording','instruction','either','family']):
            def blocked(i,j):
                if rule=='recording':return j in recordings
                if rule=='instruction':return i in instructions
                if rule=='either':return i in instructions or j in recordings
                if rule=='family':return i in both or peer[i] in both
                return False
            pairs={(i,j)for i,j in keep if not blocked(i,j)}
            valid={i for i,j in pairs if i==j}
            contrasts={i for i in valid if (i,peer[i]) in pairs}
            full=sum(peer[i]in contrasts for i in contrasts)//2
            total=len({frozenset([i,peer[i]]) for i,j in pairs})
            result.append([target,rule,len(pairs),len(valid),len(pairs)-len(valid),len(contrasts),full,total])
    return audit.text('file exclude_if_seen rows positives negatives contrasts full_families represented_families', result)


class Test(unittest.TestCase):
    def test_swaps(self):
        records = fixture(['MSSM','MSM-','-MS-','MMMS','SMSS'])
        profile = audit.profile(audit.families(records))
        self.assertEqual(audit.count(profile),reference(records))

    def test_invalid(self):
        rows = fixture(['MSSM'])
        bad = dict(rows[0][1],trajectory_id='x')
        for example in [rows+[rows[0]],rows[2:],rows+[('S',bad)],rows+[('S',dict(bad,label='negative'))]]:
            with self.assertRaises(ValueError):
                audit.families(example)

    def test_allocation(self):
        p = dict(csv.reader((audit.HOME/'families.csv').read_text().splitlines()[1:]))
        rows=fixture([pattern for pattern,count in p.items() for _ in range(int(count))])
        groups=audit.families(rows)
        _,counts=audit.optimize(audit.profile(groups))
        s=audit.allocation(groups,counts)
        test={r['trajectory_id'] for r in csv.DictReader(io.StringIO(s)) if r['role']=='test'}
        self.assertEqual(len(test),605)
        self.assertEqual(sum(r['trajectory_id']in test for k,r in rows if k=='S'),230)
        for vals in groups.values():
            self.assertEqual(len({i in test for _,i in vals.values()}),1)

    def test_release(self):
        rows = audit.fetch() if ONLINE else self.records()
        self.assertEqual(reference(rows),(audit.HOME/'overlap.csv').read_text())

    @staticmethod
    def records():
        p = list(csv.reader((audit.HOME/'families.csv').read_text().splitlines()[1:]))
        return fixture([pattern for pattern,count in p for _ in range(int(count))])


ONLINE='--online'in sys.argv
if __name__=='__main__':
    if ONLINE:
        sys.argv.remove('--online')
    unittest.main()
