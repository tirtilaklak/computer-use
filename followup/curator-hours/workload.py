"""Reconcile all WebArena-Pro GenericAgent inventories. Read metadata only."""
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import json,gzip
ROOT='https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_generic_agent/resolve/4cd87da65623ce92a9bfe5de5f38a2f8b88837d7/'
PIN='2de2bb7bfb68c3679d22ce4e46ccb6c3e5781640f97e192f6c67946a774bdfc8'

def require(x):
    if not x:
        raise ValueError('Source drift or inconsistent recording inventory')

def get(k):
    with urlopen(ROOT+k,timeout=90) as f:
        return f.read()

def records():
    manifest=get('SHA256SUMS')
    require(sha256(manifest).hexdigest()==PIN)
    wanted={p:h for h,p in (line.split() for line in manifest.decode().splitlines())
            if p.startswith('metadata/') or p=='file_inventory.jsonl.gz'}
    require(len(wanted)==10)
    with ThreadPoolExecutor(4) as t:
        data=dict(zip(wanted,t.map(get,wanted)))
    require(all(sha256(data[k]).hexdigest()==v for k,v in wanted.items()))
    files=defaultdict(list)
    for row in gzip.decompress(data.pop('file_inventory.jsonl.gz')).splitlines():
        f=json.loads(row)
        key,sep,path=f['path'].partition('/episode/')
        if sep:
            files[key+'/episode'].append((path,f['size'],f['sha256']))
    require(len(files)==2700)
    tasks=defaultdict(list)
    for payload in data.values():
        for line in payload.splitlines():
            r=json.loads(line)
            pairs=tuple(sorted(files.pop(r['episode_dir'])))
            require(pairs and len({k[0] for k in pairs})==len(pairs))
            require(r['valid'] and r['success']==(r['reward']==1))
            tasks[r['task_id']].append((r,pairs))
    require(not files and len(tasks)==300 and all(len(v)==9 for v in tasks.values()))
    return tasks

def summarize(tasks):
    all_rows,unique=Counter(),Counter()
    hist=Counter()
    for rows in tasks.values():
        seen={}
        for r,inv in rows:
            cost=dict(labels=1,files=len(inv),bytes=sum(t[1] for t in inv),agent_steps=r['n_steps'])
            all_rows.update(cost)
            if inv not in seen:
                unique.update(cost)
                seen[inv]=cost
            else:
                require(seen[inv]==cost)
        hist[str(len(seen))]+=1
    return dict(tasks_by_distinct_count=dict(hist),by_label=dict(all_rows),
                once_per_inventory=dict(unique),repeated=dict(all_rows-unique))

if __name__=='__main__':
    result=summarize(records())
    print(json.dumps(result,indent=2))
    require(result==json.loads(Path(__file__).with_name('workload.json').read_text()))
