"""Compare released source paths to full episode inventories. Only fetch public metadata."""
from pathlib import Path
import subprocess
base=Path(__file__).resolve().parent
if not __debug__:
 raise RuntimeError("Run without -O to verify every input")
def fetch(url):
 return subprocess.check_output(['curl','-qfsSL','--max-time','80','--retry','1',url])
from itertools import combinations
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json
from concurrent.futures import ThreadPoolExecutor
output={}
for name,rev,width in [('generic_agent','4cd87da65623ce92a9bfe5de5f38a2f8b88837d7',9),('coding_agents','e0736e66af0577acaf3a117ec1a065e4a98278bf',5)]:
 url=f'https://huggingface.co/datasets/WebArena-Pro/neurips_2026_traces_{name}/resolve/{rev}/'
 sums=fetch(url+'SHA256SUMS')
 ids={p:h for h,p in [line.split()for line in sums.decode().splitlines()] if p.startswith('metadata/')or p.endswith('jsonl.gz')}
 def run(path):
  b=fetch(url+path)
  assert sha256(b).hexdigest()==ids[path]
  return b
 with ThreadPoolExecutor(4) as ex:
  entries=dict(zip(ids,ex.map(run,ids)))
 panel=defaultdict(list)
 for path,body in entries.items():
  if not path.startswith('metadata/'): continue
  rows=[json.loads(r)for r in body.splitlines()]
  assert len(rows)==300 and len({r['task_id']for r in rows})==300
  for r in rows:
   assert r['success']==(r['reward']==1) and r.get('valid',r.get('accepted_outcome'))==True
   panel[r['task_id']].append(r)
 assert len(panel)==300
 files=defaultdict(list)
 if width==9:
  for row in gzip.decompress(entries['file_inventory.jsonl.gz']).splitlines():
   x=json.loads(row)
   if '/episode/' in x['path']:
    path,file=x['path'].split('/episode/')
    files[path+'/episode'].append((file,x['sha256'],x['size']))
  for rows in panel.values():
   for r in rows:
    inv=files[r['episode_dir']]
    assert inv and len(set(a for a,b,c in inv))==len(inv)
    r['inventory']=tuple(sorted(inv))
  assert len(files)==2700
  keys=['inventory','source_trajectory_summary','trajectory_summary_sha256','final_step_sha256','exp_args_sha256','summary_sha256','n_steps']
 else: keys=['native_result_sha256','core_result_sha256','evaluation_sha256','steps']
 table={}
 for k in keys:
  c=Counter()
  errors=[]
  for task in sorted(panel):
   rows=panel[task]
   assert len(rows)==width
   passes=[r for r in rows if r['success']]
   for a,b in combinations(rows,2):
    same=a[k]==b[k]
    truth=a[keys[0]]==b[keys[0]]
    c['pairs']+=1
    c['equal']+=same
    c['equal_when_reference_differs']+=same and not truth
    c['different_when_reference_equal']+=truth and not same
   n=len({r[k] for r in passes})
   c['pass_labels']+=len(passes)
   c['covered']+=n>=1
   c['two_labels']+=len(passes)>=2
   c['two_distinct']+=n>=2
   if (len({r[keys[0]]for r in passes})>=2)!=(n>=2):errors.append(task)
  table[k]=dict(c,changed=errors)
 additions=[41,64,65,68,77,94,95,169,214]
 output[name]=dict(base_url=url,checksums_sha256=sha256(sums).hexdigest(),checked=ids,reference=keys[0],comparison=table,full_credit_labels_in_nine_additions={i:sum(r['success']for r in panel[i])for i in additions},full_credit_labels_in_seven_shared={i:sum(r['success']for r in panel[i])for i in [90,131,152,228,235,240,257]})
assert json.loads(json.dumps(output))==json.loads((base/'signals.json').read_text())
print('All metadata and inventory comparisons reproduced.')
