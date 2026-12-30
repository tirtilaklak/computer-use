"""Build a single period's listing after the clock starts. Keep outputs local."""
import argparse
import json
import os
from pathlib import Path
import sys
from check import fields, grouping, no_repeated_keys, require


def stage(draw, rows, slot, period):
    require(1<=slot<=8 and period in (1,2),'Bad slot')
    method,pool=draw['people'][slot-1]['sessions'][period-1]['arm'].split('-')
    tasks=[]
    alias=1
    for task,r in enumerate(rows,1):
        paths=r['paths']
        if task in draw[pool]:
            tasks.append(dict(task=task,first=alias,paths=paths))
        alias+=len(paths)
    return dict(method=method,tasks=tasks)


def build(staged, root):
    fields(staged,'method tasks')
    method=staged['method']
    require(method in ('plain','group'),'Unexpected method')
    require(root.is_dir() and not root.is_symlink(),'Use a read-only root')
    output=[]
    for row in staged['tasks']:
        fields(row,'task first paths')
        paths=row['paths']
        groups=(grouping(root.resolve(),paths) if method=='group'
                else [[i] for i in range(1,len(paths)+1)])
        def entry(i):
            return dict(recording=row['first']+i-1,path=paths[i-1])
        output.append(dict(task=row['task'],entries=[
            dict(first=entry(g[0]),aliases=[entry(i) for i in g[1:]]) for g in groups]))
    return output


if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('staged','root','out'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    try:
        staged=json.loads(a.staged.read_bytes(),object_pairs_hook=no_repeated_keys)
        out=build(staged,a.root)
        with a.out.open('x') as f:
            json.dump(out,f,indent=2)
    except (ValueError,TypeError,KeyError,OSError,IndexError,RecursionError):
        sys.exit('Check the sealed input, recording root and new destination.')
