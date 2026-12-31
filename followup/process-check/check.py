"""Rebuild the two screens. No trajectories or participant data are required offline."""
from collections import Counter,defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from math import comb
import csv,io,json,argparse,sys
HERE=Path(__file__).resolve().parent
STEP_HASH="0a640d8c182ecc9acefcbd8077fee22f9f1078aef078acc8333a50ef40e2753f"
PLAN="0371e913c5a727193c6c1288b65307d0a14ed9e11f01d4bc320bafa44580a902"

def need(ok,reason):
    if not ok:raise ValueError(reason)

def process(r):
    success,side,loop,opt=r
    need(success in ('Successful','Unsuccessful','Unsure') and side in ('Yes','No','Unsure')
         and loop in ('Yes','No') and opt in ('1. Complete Failure','2. Suboptimal',
         '3. Somewhat Optimal','4. Completely Optimal','Unsure'),'Unrecognized category')
    ok=success=='Successful'
    clean=ok and side==loop=='No'
    return (ok,clean,clean and opt[0] in '34',clean and opt[0]=='4',ok and (side=='Yes' or loop=='Yes'))

def select(rs,choice):
    votes=[process(r) for r in rs]
    if choice in ('first','last'):return votes[0 if choice=='first' else -1]
    return tuple((all if choice=='all' else any)(col) for col in zip(*votes))

def pairs(data):
    grouped=defaultdict(list)
    flags=Counter()
    for bench,task,goal,auto,grades in data:
        norm=task.replace('.improved','').replace('.resized','')
        grouped[bench,norm].append((goal,task,auto,grades))
        if process(grades[0])[0]:
            flags[(grades[0][1],grades[0][2])]+=1
    hist=Counter()
    for (bench,_),runs in grouped.items():
        byid=defaultdict(list)
        for r in runs:byid[r[1]].append(r)
        samples=[('split',runs)]+[('literal',s)for s in byid.values()]
        if len(set(r[0]for r in runs))==1:samples.append(('same_goal',runs))
        for scope,sample in samples:
            for choice in ('first','last','all','any'):
                decisions=[select(r[-1],choice)for r in sample]
                machine=sum(r[2]for r in sample)
                totals=tuple(sum(col)for col in zip(*decisions))
                hist[(scope,choice,len(sample),machine,*totals)]+=1
    return sorted([*k,v] for k,v in hist.items()),sorted([*k,v]for k,v in flags.items())

def positions(n,k):
    k=min(k,n)
    # At k=1 inspect the lower middle. At k>=2 use floor-spaced positions, including endpoints.
    return (set(range(k)),set(range(n-k,n)),
            {(n-1)//2} if k==1 else {i*(n-1)//(k-1)for i in range(k)})

def screens(data):
    labels,digest=data
    need(digest==STEP_HASH,'CUAStepBench source drift')
    hist=Counter()
    drops=Counter()
    for bench,row in labels:
        grade=row['judge_result']
        need(grade in ('true','false'),'Unknown outcome')
        region={'agentnet':'desktop','zxk_data':'mobile'}.get(bench,'web')
        steps=row['step_annotations']
        ordered=sorted(steps,key=int)
        labels=[steps[t]for t in ordered]
        need(set(labels)<={'good','bad'},'Unknown action grade')
        need([x=='good' for x in labels]==row['subcriteria']['answer_step'],'Conflicting labels')
        if not labels or list(map(int,ordered))!=list(range(len(labels))):
            drops[('gap' if labels else 'empty',grade)]+=1
            continue
        if grade!='true':continue
        bad={i for i,l in enumerate(labels)if l=='bad'}
        n=len(labels)
        for k in range(1,6):
            a,b,c=[int(bool(indices & bad))for indices in positions(n,k)]
            hist[(region,k,n,len(bad),a,b,c)]+=1
    return sorted([*key,v]for key,v in hist.items()),sorted([*key,v]for key,v in drops.items())

def tabulate(p,s):
    totals=[]
    for scope in ('same_goal','split','literal'):
        for rater in ('first','last','all','any'):
            sample=[r[2:]for r in p if r[:2]==[scope,rater]]
            for target in range(3):
                t=all_ok=mixed=none=lost=open_pairs=0
                value=Fraction()
                for n,a,h,clean,better,best,flags,count in sample:
                    need(0<=best<=better<=clean<=h<=n and 0<=a<=n and 0<=flags<=h,'Pair counts')
                    t+=count
                    if h<2:continue
                    eligible=(clean,better,best)[target]
                    if eligible==h:all_ok+=count
                    elif eligible>=2:mixed+=count
                    else:none+=count
                    value+=count*Fraction(comb(eligible,2),comb(h,2))
                    lost+=count*(a<2 and eligible>=2)
                    open_pairs+=count*(a<2)
                totals.append([scope,rater,['no_flags','plus_3','plus_4'][target],t,all_ok+mixed+none,
                               all_ok,mixed,none,all_ok+mixed,str(value),open_pairs,lost])
    actions=[]
    for region in ('all','desktop','mobile','web'):
        for k in range(1,6):
            sample=[r[2:]for r in s if r[1]==k and region in ('all',r[0])]
            runs=bad=multi=labels=cost=first=last=spread=0
            uniform=Fraction()
            for n,b,f,l,m,count in sample:
                need(0<=b<=n and n>0 and count>0 and all(i in (0,1) and i<=b for i in (f,l,m)),'Action counts')
                v=min(n,k)
                runs+=count
                labels+=count*n
                cost+=count*v
                bad+=count*(b>0)
                multi+=count*(b>=2)
                first+=count*f
                last+=count*l
                spread+=count*m
                uniform+=count*(1-Fraction(comb(n-b,v),comb(n,v)))
            actions.append([region,k,runs,labels,bad,multi,cost,first,last,spread,round(float(uniform),6)])
    return totals,actions

def csvtext(header,rows):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(header.split())
    w.writerows(rows)
    return s.getvalue()

def derive(grades,steps):
    p,flags=pairs(grades)
    s,drops=screens(steps)
    return dict(pairs=p,steps=s,reasons=flags,exclusions=drops)

def compute(profiles):
    p,s=tabulate(profiles['pairs'],profiles['steps'])
    return {'pair-results.csv':csvtext('scope vote filter task_groups human_pairs all_pairs_ok some_pairs_ok no_pair_ok retains_pair random_expected missed_original_by_auto missed_retained_by_auto',p),
            'step-results.csv':csvtext('platform cap successes labels any_bad multiple_bad checked first_hits last_hits spread_hits expected_random_hits',s)}

def main():
    args=argparse.ArgumentParser()
    args.add_argument('--online',action='store_true')
    options=args.parse_args()
    need(sha256((HERE/'PLAN.md').read_bytes()).hexdigest()==PLAN,'Plan changed')
    profile=json.loads((HERE/'counts.json').read_text())
    if options.online:
        sys.path.insert(0,str(HERE))
        import source
        import automation
        records=source.pairdata()
        need(derive(records,source.steps())==profile,'Inputs differ')
        need(automation.pools(records)==(HERE/'automation.csv').read_text(),'Filter results differ')
    for name,text in compute(profile).items():
        need(text.encode()==(HERE/name).read_bytes(),name)
    print('Verified 36 pair comparisons and 20 action comparisons.')

if __name__=='__main__':main()
