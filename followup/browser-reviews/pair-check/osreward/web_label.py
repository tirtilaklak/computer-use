"""Read only task keys, agent, platform and adjudicated outcomes. No screenshots required."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv, hashlib, io, json, re, time, sys
from pathlib import Path
import pyarrow.parquet as pq
import requests

REV = '60dbd2896b0b04b0bdad4262f50705eca62cf955'
BASE = 'https://huggingface.co/datasets/OS-Copilot/OSReward/resolve/' + REV + '/parquet/full/'
COLUMNS = ['trace_id','task_id','agent','platform','human_label']


class Remote(io.RawIOBase):
    def __init__(self, name):
        self.name = name
        self.p = 0
        self.session = requests.Session()
        self.size = None
        self.get('-8')

    def get(self, span):
        for attempt in range(5):
            try:
                with self.session.get(BASE + self.name, headers={'Range':'bytes='+span},
                                      stream=True, timeout=40) as r:
                    if r.status_code != 206:
                        raise ValueError('Range unavailable: HTTP ' + str(r.status_code))
                    a,b,total = map(int,re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', r.headers['Content-Range']).groups())
                    if (span != '-8' and span != f'{a}-{b}') or b-a>2_000_000 or self.size not in (None,total):
                        raise ValueError('Unexpected range')
                    self.size=total
                    out=r.content
                    if len(out)!=b-a+1:
                        raise ValueError('Incomplete range')
                    return out
            except Exception:
                if attempt == 4:
                    raise ValueError(f'Could not retrieve selected bytes from {self.name}') from None
                time.sleep(2**attempt)

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.p

    def seek(self, offset, whence=0):
        self.p = (0, self.p, self.size)[whence]+offset
        return self.p

    def read(self, n=-1):
        end = min(self.size, self.p+n) if n>=0 else self.size
        if self.p >= end: return b''
        data=self.get(f'{self.p}-{end-1}')
        self.p=end
        return data


def shard(i):
    name=f'test-{i:05d}-of-00036.parquet'
    with Remote(name) as f:
        tab=pq.ParquetFile(f)
        if not set(COLUMNS)<=set(tab.schema_arrow.names):
            raise ValueError('Missing expected public fields')
        out=tab.read(columns=COLUMNS, use_threads=False).to_pylist()
        f.session.close()
        return out


def collect():
    with ThreadPoolExecutor(3) as ex:
        return [x for chunk in ex.map(shard, range(36)) for x in chunk]


def summarize(rows):
    if len({r['trace_id'] for r in rows})!=len(rows) or any(not all(r.get(k) for k in COLUMNS) for r in rows):
        raise ValueError('Missing data or duplicate IDs')
    if Counter(r['human_label'] for r in rows)!={'FAIL':579,'SUCCESS':440}:
        raise ValueError('Check label distribution')
    if Counter(r['platform'] for r in rows)!={'Web':166,'Mobile':256,'Ubuntu':585,'Windows':12}:
        raise ValueError('Check platform totals')
    groups=defaultdict(list)
    for r in rows:
        groups[r['platform'],r['task_id']].append(r)
    if len({r['task_id'] for r in rows})!=656:raise ValueError('Check task keys')
    out={}
    for label in ('Web','Mobile','Ubuntu','Windows'):
        tasks=[g for (platform,key),g in groups.items() if platform==label]
        good=[[r['agent'] for r in g if r['human_label']=='SUCCESS'] for g in tasks]
        out[label]=dict(traces=sum(map(len,tasks)),tasks=len(tasks),two_runs=sum(len(t)>=2 for t in tasks),
            two_agents=sum(len({r['agent'] for r in g})>=2 for g in tasks),
            successes=sum(map(len,good)),one_success=sum(bool(t) for t in good),
            two_successes=sum(len(t)>=2 for t in good),two_successful_agents=sum(len(set(t))>=2 for t in good))
    return out


if __name__=='__main__':
    rows=collect()
    data=summarize(rows)
    print(json.dumps(data,indent=2))
    print('SHA-256 of ordered selected columns', hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
