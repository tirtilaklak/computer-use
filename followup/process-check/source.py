"""Read only source annotation files and the pinned functional judgments."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
from urllib.error import HTTPError,URLError
import re,json,time,csv,io,sys
HERE=Path(__file__).resolve().parent
CUA="ZJUSCL/CUAStepBench"
REV="f6c558103e5ad092db0b09005a87e7380d62e510"
TAIL="judge/human-annotated-zzh/result.json"
def need(ok,why):
    if not ok:raise ValueError(why)

def read(url):
    for attempt in range(5):
        try:
            with urlopen(url,timeout=45)as response:
                chunk=response.read(4_000_001)
            need(len(chunk)<=4_000_000,'File larger than expected')
            return chunk
        except (HTTPError,URLError,TimeoutError)as exc:
            if attempt==4: raise
            time.sleep(65 if getattr(exc,'code',0)==429 else 2**attempt)

def steps():
    j=json.loads(read(f'https://huggingface.co/api/datasets/{CUA}/revision/{REV}'))
    need(j['sha']==REV,'Revision mismatch')
    files=[r['rfilename'] for r in j['siblings']]
    names=sorted(path for path in files if path.endswith('/'+TAIL))
    need(len(names)==len(set(names))==278,'Incomplete result list')
    need({p[:-len(TAIL)] for p in names}=={p[:-len('metafile.json')] for p in files if p.endswith('/metafile.json')},'Unmatched tasks')
    def get(p):
        need('..' not in p.split('/') and not p.startswith('/'),'Unexpected path')
        raw=read(f'https://huggingface.co/datasets/{CUA}/resolve/{REV}/'+quote(p))
        j=json.loads(raw)
        return (p.split('/')[0],{k:j.get(k) for k in ['judge_result','step_annotations','subcriteria']},p.encode()+b'\0'+sha256(raw).digest())
    with ThreadPoolExecutor(5)as pool: rows=list(pool.map(get,names))
    return [[k,j] for k,j,_ in rows],sha256(b''.join(d for _,_,d in rows)).hexdigest()

def pairdata():
    src=HERE.parent/'external'/'check.py'
    spec=spec_from_file_location('external_check',src)
    ext=module_from_spec(spec)
    spec.loader.exec_module(ext)
    ratings=ext.selected()
    with ThreadPoolExecutor(7)as pool:
        data=list(pool.map(ext.fetch,sorted(ratings)))
    need(sha256(b''.join(z[3] for z in data)).hexdigest()==ext.JUDGMENTS,'Judgments changed')
    need(ext.aggregate(ratings,data)==json.loads((src.parent/'profiles.json').read_text()),'Task profile mismatch')
    grades={}
    for r in ext.read_csv('annotations'):
        k=r['task_id'],r['model_name']
        grades.setdefault(k,[]).append([r['trajectory_'+s]for s in ('success','side_effect','looping','optimality')])
    output=[]
    for key,(_,auto,digest,_) in zip(sorted(ratings),data):
        group,task,agent=key
        values=grades[task,agent]
        need([v[0]for v in values]==ratings[key], 'Annotation order mismatch')
        output.append([group,task,digest.hex(),auto,values])
    return output
