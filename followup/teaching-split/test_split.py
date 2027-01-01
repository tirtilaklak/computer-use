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

    def test_profile_import(self):
        data = (audit.HOME/'families.csv').read_text()
        for bad in [data + data.splitlines()[1] + '\n', data.replace('positions,', 'groups,'),
                    data.replace('-MM-,32', '-MM-,31').replace('-SS-,46', '-SS-,47')]:
            with self.assertRaises(ValueError):
                audit.read_profile(bad)

    def test_assignment_edits(self):
        rows = self.records()
        groups = audit.families(rows)
        _, counts = audit.optimize(audit.profile(groups))
        body = audit.allocation(groups, counts)
        trial = list(csv.reader(io.StringIO(body)))[1:]
        def pack(data):
            return audit.text('trajectory_id role', data)
        audit.verify_assignment(groups, pack(reversed(trial)), body)
        for bad in (trial[:-1], trial+trial[:1], [['changed',trial[0][1]]]+trial[1:],
                    [[trial[0][0],'unknown']]+trial[1:]):
            with self.assertRaises(ValueError):
                audit.verify_assignment(groups, pack(bad), body)
        # Swapping like items leaves file sizes, class totals and move counts intact.
        roles = dict(trial)
        pools = {}
        for origin,row in rows:
            item = row['trajectory_id']
            pools.setdefault((origin, row['label']), {})[roles[item]] = item
        both = next(pair for pair in pools.values() if len(pair)==2)
        first, second = both['test'], both['lesson']
        roles[first], roles[second] = roles[second], roles[first]
        with self.assertRaisesRegex(ValueError, 'Family crosses roles'):
            audit.verify_assignment(groups, pack(roles.items()), body)
        # Two whole families with identical origin patterns can trade roles without
        # changing any count. The specified tie break still fixes their identities.
        roles = dict(trial)
        pools = {}
        for g in groups.values():
            pattern = tuple((pos, x[0]) for pos, x in g.items())
            items = [item for _, item in g.values()]
            pools.setdefault(pattern, {})[roles[items[0]]] = items
        both = next(pair for pair in pools.values() if len(pair)==2)
        for first,second in zip(both['test'],both['lesson']):
            roles[first], roles[second] = roles[second], roles[first]
        with self.assertRaisesRegex(ValueError, 'tie break'):
            audit.verify_assignment(groups, pack(roles.items()), body)

    def test_independent_frontier(self):
        # Independent include/exclude recurrence. Track the most retained
        # Main rows for every relevant (families, positives) combination.
        groups = audit.families(self.records())
        # At least 152 families fill 605 rows. A test with >=249 positives
        # holds at most 178 families. No such test can exceed 301 positives.
        best = [[-10000]*302 for _ in range(179)]
        best[0][0] = 0
        for count,g in enumerate(groups.values(),1):
            added = sum(pos in (0,3) for pos in g)
            kept = sum(side == 'M' for side,_ in g.values())
            for f in range(min(count,178),0,-1):
                here,prev = best[f],best[f-1]
                for p in range(added,min(301,2*f)+1):
                    here[p] = max(here[p],prev[p-added]+kept)
        for d in range(192,231):
            possible = [605-2*f for f in range(152,179) if best[f][605-2*f]>=605-d]
            self.assertEqual(max(possible),d-d%2+57)

    def test_budget_frontier(self):
        rows = self.records()
        groups = audit.families(rows)
        patterns = audit.profile(groups)
        for budget in [191, 231, 200.5]:
            with self.assertRaises(ValueError):
                audit.optimize(patterns, budget)
        for budget in range(192, 231):
            with self.subTest(budget=budget):
                table,places = audit.optimize(patterns, budget)
                self.assertEqual(table, (audit.HOME/'reassignment.csv').read_text())
                csvtext = audit.allocation(groups, places)
                audit.verify_assignment(groups, csvtext, csvtext)
                chosen = {r['trajectory_id'] for r in csv.DictReader(io.StringIO(csvtext))
                          if r['role']=='test'}
                used = budget-budget%2
                self.assertEqual(len(chosen),605)
                self.assertEqual(sum(k=='M' and r['trajectory_id'] not in chosen
                                     for k,r in rows),used)
                self.assertEqual(sum(r['label']=='positive' and r['trajectory_id'] in chosen
                                     for k,r in rows),used+57)
                if budget in [192,230]:
                    self.assertEqual(places, (32,43,103) if budget==192 else (8,15,136))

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
