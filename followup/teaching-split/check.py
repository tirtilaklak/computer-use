"""Audit a lesson/test reuse of AgentHorizon metadata. Python 3.11, standard library."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import urlopen

HOME = Path(__file__).resolve().parent
BASE = 'https://huggingface.co/datasets/ServiceNow/AgentHorizon/resolve/c9fcd9fd857657cb86ae2b3cc35ea2271889bec1/'
DOC = 'https://raw.githubusercontent.com/ServiceNow/agenthorizon/ffd887315b22f919758a3b3e70953658f2dcf588/docs/benchmark-construction.md'
SOURCES = {
    'M': (BASE+'AgentHorizon.jsonl', '66d2d9502180f2120c0833bf93392ba93de03eedb56aeaa901a4fa1628b721a9'),
    'S': (BASE+'AgentHorizon-Simple.jsonl', '64b8af8b2066f9bcf92bb8c161b3713e1fabe2b12c3c5d991a860bc9a5b94ed4'),
    'hours': (DOC, '85e2c060c3b0e94f8c69dcb0e0da239a8e3196c2c69cd9d55bb576ab91ea7051'),
}
PLANS = {'plan.md':'c69f02ac18b45e4901d3c82b0a18f3ab0ff2146b0a49ab6eb0911a8f8cf5d0c4',
         'extension.md':'337f44c8b319f3c7e3dea69b478ffd2e148ba5df20ac49bb13884fe331715738'}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def text(header, rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(header.split())
    writer.writerows(rows)
    return stream.getvalue()


def fetch():
    result = {}
    for k, (url, digest) in SOURCES.items():
        with urlopen(url, timeout=40) as response:
            raw = response.read(500_001)
        require(sha256(raw).hexdigest() == digest, 'Unexpected source '+k)
        result[k] = raw.decode().splitlines()
    for h, title in zip((3400,1445,212.5,1020), ('Annotation','First review','Failure-type review','Second-stage review')):
        line, = [s for s in result['hours'] if s.startswith('| '+title+' |')]
        require(float(line.split('|')[3].replace(',','')) == h, 'Effort differs')
    return [(k,json.loads(line)) for k in ('M','S') for line in result[k]]


def families(rows):
    """Group by sibling pair. In each family the four cells are AA, AB, BA and BB."""
    peer, seen = {}, set()
    for split, row in rows:
        i, j, name = row['instruction_id'], row['steps_id'], row['trajectory_id']
        require(split in ('M','S') and all(isinstance(x,str) and x for x in (i,j,name)), 'Missing ID')
        require(name not in seen, 'Repeated item')
        seen.add(name)
        require(row['label'] == ('positive' if i==j else 'negative'), 'Label mismatch')
        if i != j:
            require(i not in peer, 'More than one swap for one instruction')
            peer[i] = j
    require(all(peer.get(j)==i for i,j in peer.items()), 'Missing reverse swap')
    groups = defaultdict(dict)
    for split, row in rows:
        i,j = row['instruction_id'], row['steps_id']
        require(i in peer, 'Unpaired instruction')
        base = min(i, peer[i])
        pos = 2*int(i!=base)+int(j!=base)
        require(pos not in groups[base], 'Repeated instruction and recording')
        groups[base][pos] = (split,row['trajectory_id'])
    return groups


def profile(groups):
    patterns = Counter()
    for g in groups.values():
        s = ''.join(g.get(i,('-',))[0] for i in range(4))
        patterns[min(s,s[::-1])] += 1
    return patterns


def count(patterns):
    out = []
    for target,source in (('MS',''),('M','S'),('S','M')):
        for rule in (['all'] if not source else ['all','recording','instruction','either','family']):
            totals = [0]*6
            for pattern, n in patterns.items():
                keep = set()
                for p,k in enumerate(pattern):
                    if k not in target:
                        continue
                    recording = pattern[p^2] == source
                    instruction = pattern[p^1] == source
                    blocked = {'all':False, 'recording':recording, 'instruction':instruction,
                               'either':recording or instruction, 'family':source in pattern}[rule]
                    if not blocked:
                        keep.add(p)
                contrasts = int({0,1} <= keep) + int({2,3} <= keep)
                row = (len(keep),len(keep & {0,3}),len(keep & {1,2}),contrasts,int(len(keep)==4),int(bool(keep)))
                totals = [t+n*v for t,v in zip(totals,row)]
            out.append([target,rule,*totals])
    return text('file exclude_if_seen rows positives negatives contrasts full_families represented_families',out)


def optimize(patterns):
    """Size allocations by enumeration, certified independently by upper bounds."""
    weights = [(4-k.count('-'),k.count('M')) for k,n in patterns.items() for _ in range(n)]
    top = {}
    for size in (2,3,4):
        totals = [0]
        for m in sorted((m for n,m in weights if n==size),reverse=True):
            totals.append(totals[-1]+m)
        top[size] = totals
    choices = []
    for a in range(len(top[2])):
        for b in range(len(top[3])):
            rest = 605-2*a-3*b
            c = rest//4
            if rest>=0 and rest%4==0 and c<len(top[4]):
                choices.append((top[2][a]+top[3][b]+top[4][c], c,b,a))
    fixed = [v for v in choices if v[2]+2*v[1]==287]
    require(choices and fixed, 'Infeasible allocation')
    # Summing positive excess over a per-row or per-family price certifies the optimum.
    require(2*max(choices)[0] == 605+sum(max(0,2*m-n) for n,m in weights), 'Size bound')
    require(max(fixed)[0] == 2*159+sum(max(0,m-2) for _,m in weights), 'Class bound')
    out = []
    for condition,options in [('size',choices),('size_and_labels',fixed)]:
        best,c,b,a = max(options)
        out.append([condition,len(options),a,b,c,b+2*c,2*(a+b+c),best,605-best,2*(605-best)])
    return text('preserve allocations two_rows three_rows four_rows positives negatives kept_main moved_each_way moved_total',out), (a,b,c)


def allocation(groups, places):
    chosen = set()
    def rank(k):
        return (-sum(v[0]=='M' for v in groups[k].values()), sha256(k.encode()).hexdigest())
    for size,number in zip((2,3,4),places):
        keys = [k for k,g in groups.items() if len(g)==size]
        chosen.update(sorted(keys,key=rank)[:number])
    rows, totals = [],Counter()
    for key,g in groups.items():
        role = 'test' if key in chosen else 'lesson'
        for p,(origin,item) in g.items():
            totals[role,p in (0,3)] += 1
            totals[role,origin] += 1
            rows.append([item,role])
    require([totals['test',True],totals['test',False],totals['test','M'],totals['lesson','S']] ==
            [287,318,375,538], 'Invalid assignment')
    return text('trajectory_id role',sorted(rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--online',action='store_true')
    parser.add_argument('--assign',type=Path,help='New local CSV of anonymous item codes and teaching roles. Requires --online.')
    args=parser.parse_args()
    for name,digest in PLANS.items():
        require(sha256((HOME/name).read_bytes()).hexdigest()==digest, 'Plan changed')
    patterns = dict(csv.reader((HOME/'families.csv').read_text().splitlines()[1:]))
    patterns = {k:int(v) for k,v in patterns.items()}
    require(sum(patterns.values())==425 and all(len(s)==4 and set(s)<={'-','M','S'} and '-' not in s[1:3]
        and s==min(s,s[::-1]) and n>0 for s,n in patterns.items()),'Bad profile')
    results = count(patterns)
    optimum,places = optimize(patterns)
    for name,body in [('overlap.csv',results),('reassignment.csv',optimum)]:
        require((HOME/name).read_text()==body, name+' differs')
    if args.online:
        groups = families(fetch())
        require(profile(groups)==patterns,'Source profile differs')
        csvtext=allocation(groups,places)
        if args.assign:
            with args.assign.open('x',newline='') as dest:
                dest.write(csvtext)
        print('Verified source files, family identities and teaching split.')
    else:
        require(not args.assign,'Use --online with --assign')
    print('Verified 425 families, overlap counts and both optimality certificates.')
    print('Review hours per available contrast: %.3f' % ((1445+212.5+1020)/523))


if __name__=='__main__':
    main()
