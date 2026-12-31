"""Exploratory check. Does automation filter entire tasks or individual runs?"""
from collections import defaultdict,Counter
from pathlib import Path
import sys,csv,io
HERE=Path(__file__).resolve().parent

def pools(records):
    grouped=defaultdict(list)
    for family,task,goal,automatic,grades in records:
        same=task.replace('.improved','').replace('.resized','')
        grouped[family,same].append((goal,automatic,grades[0][:3]==['Successful','No','No']))
    bins=Counter()
    for runs in grouped.values():
        if len({g for g,_,_ in runs})!=1 or sum(clean for _,_,clean in runs)<2:continue
        auto=sum(a for _,a,_ in runs)
        both=sum(a and c for _,a,c in runs)
        bins[min(auto,2),min(both,2)]+=1
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['automated_passes_capped_at_two','also_qualify_capped_at_two','tasks'])
    for (a,b),count in sorted(bins.items()):w.writerow([a,b,count])
    return out.getvalue()

def verify(text):
    rows=list(csv.DictReader(io.StringIO(text)))
    values=[tuple(map(int,r.values())) for r in rows]
    if any(not (0<=b<=a<=2 and n>0)for a,b,n in values):raise ValueError('Invalid cell')
    totals=[sum(n for a,b,n in values if yes(a,b))for yes in (lambda a,b:True,lambda a,b:a==2,lambda a,b:b==2)]
    if totals!=[60,35,33]:raise ValueError(totals)
    print('Eligible tasks, after task filter, after run filter:',*totals)

if __name__=='__main__':
    text=(HERE/'automation.csv').read_text()
    verify(text)
    if '--online' in sys.argv:
        sys.path.insert(0,str(HERE))
        import source
        if pools(source.pairdata())!=text:raise ValueError('Source differs')
        print('Rebuilt from the pinned source files.')
