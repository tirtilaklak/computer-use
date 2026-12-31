"""Small enumerations independent of the closed-form expectations."""
from itertools import combinations, product
from fractions import Fraction
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c

class Audit(unittest.TestCase):
    def test_pair_choices(self):
        for n in range(2,10):
            pairs=list(combinations(range(n),2))
            for good in range(n+1):
                item=['same_goal','first',n,1,n,good,good,good,n-good,1]
                r=c.tabulate([item],[])[0][0]
                passed=[j<good for _,j in pairs]
                self.assertEqual(Fraction(r[9]),Fraction(sum(passed),len(passed)))
                self.assertEqual(r[5:9],[all(passed),any(passed) and not all(passed),not any(passed),any(passed)])
                self.assertEqual(r[-1],any(passed))

    def test_action_choices(self):
        for n in range(1,8):
            for k in range(1,6):
                sels=list(combinations(range(n),min(k,n)))
                for bad in range(n+1):
                    item=['desktop',k,n,bad,0,0,0,1]
                    row=c.tabulate([],[item])[1][k-1]
                    hits=sum(bool(set(s)&set(range(bad))) for s in sels)
                    self.assertEqual(row[-1],round(hits/len(sels),6))
                    self.assertEqual(len(c.positions(n,k)[2]),min(n,k))
        self.assertEqual(c.positions(8,3)[2],{0,3,7})

    def test_votes(self):
        yes=['Successful','No','No','4. Completely Optimal']
        maybe=['Successful','Unsure','No','Unsure']
        self.assertEqual(c.process(maybe),(True,False,False,False,False))
        self.assertTrue(c.select([yes,maybe],'any')[1])
        self.assertFalse(c.select([yes,maybe],'all')[1])
        with self.assertRaises(ValueError):c.process(['unknown',*yes[1:]])

    def test_goals(self):
        rs=[['Successful','No','No','Unsure']]
        data=[['b','x','g1',True,rs],['b','x.improved','g2',False,rs]]
        p,_=c.pairs(data)
        self.assertEqual({r[0]for r in p},{'split','literal'})

    def test_gaps(self):
        def record(steps):
            return ['agentnet',dict(judge_result='true',step_annotations=steps,subcriteria={'answer_step':[True]*len(steps)})]
        h,d=c.screens([[record({}),record({'1':'good'}),record({'0':'good'})],c.STEP_HASH])
        self.assertEqual(len(h),5)
        self.assertEqual(d,[['empty','true',1],['gap','true',1]])
        with self.assertRaises(ValueError):c.screens([[record({'0':'bad'})],c.STEP_HASH])
        with self.assertRaises(ValueError):c.screens([[],'bad hash'])

if __name__=='__main__':unittest.main()
