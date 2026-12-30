"""Synthetic local regression tests. No participant entries or real recordings."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from copy import deepcopy
from itertools import product
import os

import field
import hour
import listing


def fixture(a,b):
    return [dict(task=t,family=t,match='one',domain='test',difficulty='short',start='common',
                 burden='low',paths=[t+'1',t+'2'],steps=3) for t in (a,b)]


def clock(token, start=1):
    ticks=[[i*hour.SEC,i*hour.SEC,'prep' if i<50 else 'review'] for i in range(3601)]
    return dict(token=token,start_ns=start,ticks=ticks)


class Timings(TestCase):
    def test_whole(self):
        c=clock('A')
        c['ticks'][-1][0]+=120000
        c['ticks'][-1][1]+=120000
        self.assertEqual(hour.validate(c,'A'),dict(prep=50,review=3550,other=0))

    def test_bad_elapsed(self):
        for k in range(7):
            c=clock('A')
            if k==0:
                c['ticks'].pop()
            if k==1:
                c['ticks'][99][1]+=hour.SEC*2
            if k==2:
                del c['ticks'][10:20]
            if k==3:
                c['token']='B'
            if k==4:
                c['ticks'][25][2]='pause'
            if k==5:
                c['ticks'].append([3601*hour.SEC,3601*hour.SEC,'review'])
            if k==6:
                c['ticks'][25][0]=True
            with self.assertRaises(ValueError):
                hour.validate(c,'A')

    def test_thirds(self):
        c=clock('A')
        for i in range(3600):
            if i:
                c['ticks'][i][0]+=300_000_000
                c['ticks'][i][1]+=300_000_000
            if i>=100:
                c['ticks'][i][2]='other'
        self.assertEqual(hour.validate(c,'A'),dict(prep=50,review=50,other=3500))


class Study(TestCase):
    def setUp(self):
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir=Path(t.name)
        self.drawdir=self.dir/'study'
        self.lock=field.freeze(fixture('a','b'),self.drawdir,'budgeted',900,'1'*64)
        self.seal,self.draw,self.rows=field.load(self.drawdir,self.lock)
        for t,i in product('ab','12'):
            folder=self.dir/(t+i)
            folder.mkdir()
            (folder/'data').write_text(t)

    def test_freeze(self):
        with self.assertRaises(FileExistsError):
            field.freeze(fixture('a','b'),self.drawdir,'paid',100,'1'*64)
        with self.assertRaises(ValueError):
            field.load(self.drawdir,'0'*64)
        p=self.drawdir/'roster.json'
        p.write_bytes(field.encode(list(reversed(self.rows))))
        with self.assertRaises(ValueError):
            field.load(self.drawdir,self.lock)

    def test_invalid_pairs(self):
        for key,value in [('paths',['a1','b1']),('paths',['a1/sub','b2']),
                          ('paths',['../file','b2']), ('start','different'),
                          ('family','a'),('burden','different'),('task','a')]:
            rows=fixture('a','b')
            rows[1][key]=value
            with self.assertRaises(ValueError):
                field.roster(rows)

    def test_inventory_leak(self):
        (self.dir/'a1'/'data').write_text('b')
        with self.assertRaises(ValueError):
            field.inventory(self.rows,self.dir)

    def test_trays_and_inventory(self):
        codes=field.inventory(self.rows,self.dir)
        self.assertEqual(len(codes),4)
        self.assertEqual(codes['1'],codes['2'])
        self.assertNotEqual(codes['1'],codes['3'])
        for n,j in product(range(1,9),(1,2)):
            stage=listing.stage(self.draw,self.rows,n,j)
            tray=listing.build(stage,self.dir)
            self.assertEqual(len(tray),1)
            entries=tray[0]['entries']
            self.assertEqual(len(entries),1 if stage['method']=='group' else 2)
            aliases=[alias for e in entries for alias in [e['first'],*e['aliases']]]
            self.assertEqual(len(aliases),2)
            self.assertTrue(all(codes[str(r['recording'])][0]==tray[0]['task'] for r in aliases))

    def test_break(self):
        file1,token,_=field.ticket(self.draw,self.seal,self.dir,1,1,'local')
        field.write(file1,clock(token))
        file2,token,earliest=field.ticket(self.draw,self.seal,self.dir,1,2,'local')
        field.write(file2,clock(token,earliest-1))
        with self.assertRaises(ValueError):
            field.times(self.draw,self.seal,self.dir,1,'local')

    def test_bound_scores(self):
        scores=deepcopy(self.draw)
        mapping=field.inventory(self.rows,self.dir)
        for p in scores['people']:
            p['status']='missing_session'
        person=scores['people'][0]
        person['status']='eligible'
        for period,s in enumerate(person['sessions'],1):
            path,token,minimum=field.ticket(self.draw,self.seal,self.dir,1,period,'x')
            field.write(path,clock(token,max(1,minimum)))
            s.update(prep=50,review=3550)
        def report():
            return field.analyze(self.draw,self.seal,mapping,self.dir,'x',scores)
        self.assertEqual(report()['complete_pairs'],1)
        self.assertIn('withheld',report())
        s['review']-=1
        with self.assertRaises(ValueError):
            report()
        s['review']+=1
        s['examples']=[dict(task=1,recording=3,inventory=1,votes=[[21,1,1,1],[22,1,1,1]])]
        with self.assertRaises(ValueError):
            report()
        s['examples']=[]
        scores['people'][2]['sessions'],scores['people'][3]['sessions']=(
            scores['people'][3]['sessions'],scores['people'][2]['sessions'])
        with self.assertRaises(ValueError):
            report()


if __name__=='__main__':
    os.umask(0o077)
    main()
