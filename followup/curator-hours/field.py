#!/usr/bin/env python3
"""Steward's offline tools for Ozdem-Field-Check-1.0. Keep outputs private."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import secrets
import sys
from collections import defaultdict

import check
from check import fields, number, array, require, no_repeated_keys
import hour
import listing

LOCK = "field-freeze-1"


def encode(o):
    return (json.dumps(o, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode()


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def read(p):
    return json.loads(p.read_bytes(), object_pairs_hook=no_repeated_keys)


def write(p, value):
    with p.open('xb') as out:
        out.write(encode(value))
        out.flush()
        os.fsync(out.fileno())


def stratum(r):
    return (r['domain'], r['difficulty'], r['start'], r['burden'], len(r['paths']))


def roster(rows):
    """Validate each independent family and its paths, then sort within strata."""
    groups = defaultdict(list)
    seen, subdirs, keys = set(), set(), set()
    for r in array(rows):
        fields(r, 'task family match domain difficulty start burden paths steps')
        for k in ('task', 'family', 'match', 'domain', 'difficulty', 'start', 'burden'):
            require(type(r[k]) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', r[k]),
                    'Use short nonidentifying codes')
        require(r['task'] not in keys, 'Task repeated')
        keys.add(r['task'])
        require(array(r['paths']), 'Missing recording')
        for name in r['paths']:
            require(type(name) is str and all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9._-]*', p)
                    for p in name.split('/')), 'Unsafe path')
            p = Path(name)
            require(p not in seen | subdirs and seen.isdisjoint(p.parents),
                    'Overlapping recording directories')
            seen.add(p)
            subdirs.update(p.parents)
        number(r['steps'], 1)
        groups[r['family']].append(r)
    require(groups, 'Empty roster')
    matches = defaultdict(list)
    for family, entries in sorted(groups.items()):
        require(len({r['match'] for r in entries}) == 1, 'Family split between matches')
        entries.sort(key=lambda r: (stratum(r), r['steps'], r['task']))
        matches[entries[0]['match']].append(entries)
    result = []
    for match, families in sorted(matches.items()):
        require(len(families) == 2, 'Need two separate families per match')
        a, b = families
        require([stratum(r) for r in a] == [stratum(r) for r in b], 'Unbalanced strata')
        result.append((a,b))
    return result


def balanced(rows):
    rng = random.SystemRandom()
    def weight(family):
        return sum(r['steps'] for r in family)
    gap = 0
    pairs = []
    groups = roster(rows)
    groups.sort(key=lambda g: -abs(weight(g[0])-weight(g[1])))
    for a, b in groups:
        delta = weight(a) - weight(b)
        if delta * gap > 0 or (delta * gap == 0 and rng.randrange(2)):
            a, b = b, a
            delta = -delta
        gap += delta
        pairs.extend(zip(a,b))
    rng.shuffle(pairs)
    return [x for pair in pairs for x in pair]


def freeze(rows, folder, basis, rest, plan):
    require(basis in ('paid','budgeted'), 'Bad time basis')
    number(rest,1)
    require(re.fullmatch('[0-9a-f]{64}',plan), 'Invalid local plan digest')
    ordered = balanced(rows)
    folder.mkdir(mode=0o700)
    draw = check.assign(8, len(ordered)//2, basis)
    # Keep the nonce private. A public digest of eight schedules alone is guessable.
    seal = dict(format=LOCK, nonce=secrets.token_hex(32), allocation=digest(draw),
                roster=digest(ordered), rest_seconds=rest, plan_sha256=plan)
    write(folder/'allocation.json',draw)
    write(folder/'roster.json',ordered)
    write(folder/'seal.json',seal)
    return digest(seal)


def load(folder, commitment):
    seal, draw, rows = [read(folder/(s+'.json')) for s in ('seal','allocation','roster')]
    require(seal['format']==LOCK and digest(seal)==commitment, 'Wrong seal')
    require(digest(rows)==seal['roster'] and digest(draw)==seal['allocation'], 'Freeze changed')
    require(len(draw['people'])==8 and all(p['status']=='pending' for p in draw['people']),
            'Need the eight original unfilled codes')
    require(draw['A']==list(range(1,len(rows)+1,2)) and draw['B']==list(range(2,len(rows)+1,2)),
            'Task codes changed')
    for a,b in roster(rows):
        for left,right in zip(a,b):
            i,j = rows.index(left),rows.index(right)
            require(i//2 == j//2, 'Bad task pair')
        require(len({rows.index(r)%2 for r in a})==1, 'Family crosses pools')
    check.analyze(dict(draw, people=[dict(p,status='missing_session') for p in draw['people']]))
    return seal,draw,rows


def inventory(rows, root):
    """Audit all files before an hour. Use a separate copy, never a curator's cache."""
    require(root.is_dir() and not root.is_symlink(), 'Use a read-only recording root')
    paths = [path for r in rows for path in r['paths']]
    task = [i for i,r in enumerate(rows,1) for path in r['paths']]
    groups = check.grouping(root.resolve(), paths)
    mapping = {}
    for code, aliases in enumerate(groups,1):
        require(len({task[k-1]%2 for k in aliases})==1, 'Same inventory in both pools')
        for k in aliases:
            mapping[str(k)] = [task[k-1],code]
    return mapping


def ticket(draw, seal, session_dir, n, j, study):
    number(n,1)
    require(n<=8 and j in (1,2), 'Bad slot')
    path = session_dir / f'{n}-{j}.json'
    arm = draw['people'][n-1]['sessions'][j-1]['arm']
    min_start = 0
    if j==2:
        first, previous, _ = ticket(draw,seal,session_dir,n,1,study)
        record = read(first)
        hour.validate(record,previous)
        min_start = record['start_ns'] + (3600+seal['rest_seconds'])*hour.SEC
    return path,dict(study=study,slot=n,period=j,arm=arm), min_start


def times(draw,seal,session_dir,n,study):
    result = []
    for j in (1,2):
        path,token,earliest=ticket(draw,seal,session_dir,n,j,study)
        record=read(path)
        durations=hour.validate(record,token)
        require(record['start_ns']>=earliest, 'Missing rest interval')
        result.append(durations)
    return result


def analyze(draw, seal, audit, session_dir, study, scored):
    require(digest({k:scored[k] for k in draw if k!='people'})==
            digest({k:draw[k] for k in draw if k!='people'}),'Wrong study')
    require(len(scored['people'])==len(draw['people']), 'Lost a slot')
    for p, target in zip(scored['people'],draw['people']):
        require(p['id']==target['id'] and [s['arm'] for s in p['sessions']]==
                [s['arm'] for s in target['sessions']], 'Reassigned slot')
        if p['status']=='eligible':
            for s,t in zip(p['sessions'],times(draw,seal,session_dir,p['id'],study)):
                require({k:s[k] for k in t}==t, 'Time differs from validated clock')
                for row in s['examples']:
                    require(audit.get(str(row['recording']))==[row['task'],row['inventory']],
                            'Wrong alias or inventory')
    return check.analyze(scored)


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd', required=True)
    f=sub.add_parser('freeze')
    f.add_argument('rows', type=Path)
    f.add_argument('folder', type=Path)
    f.add_argument('basis', choices=['budgeted','paid'])
    f.add_argument('break_seconds', type=int)
    f.add_argument('plan', type=Path)
    for cmd in ('verify','audit','stage','clock','times','analyze'):
        c=sub.add_parser(cmd)
        c.add_argument('folder', type=Path)
        c.add_argument('commitment')
        if cmd in ('verify','audit'):
            c.add_argument('plan', type=Path)
        if cmd=='audit':
            c.add_argument('root',type=Path)
            c.add_argument('--authorized',action='store_true',required=True)
        if cmd in ('clock','times','analyze','stage'):
            c.add_argument('audit_commitment')
        if cmd in ('clock','times','analyze'):
            c.add_argument('sessions',type=Path)
        if cmd in ('clock','times','stage'):
            c.add_argument('slot',type=int)
        if cmd in ('clock','stage'):
            c.add_argument('period',type=int,choices=[1,2])
        if cmd=='stage':
            c.add_argument('destination',type=Path)
        if cmd=='analyze':
            c.add_argument('scored',type=Path)
    a=p.parse_args()
    if a.cmd=='freeze':
        plan=a.plan.read_bytes()
        require(plan.strip(),'Empty plan')
        print(freeze(read(a.rows),a.folder,a.basis,a.break_seconds,hashlib.sha256(plan).hexdigest()))
        return
    seal,draw,rows=load(a.folder,a.commitment)
    if a.cmd in ('verify','audit'):
        require(hashlib.sha256(a.plan.read_bytes()).hexdigest()==seal['plan_sha256'],'Plan changed')
        print(f'Verified eight unfilled codes and {len(rows)//2} pairs')
        if a.cmd=='audit':
            obj=dict(study=a.commitment, inventory=inventory(rows,a.root))
            write(a.folder/'audit.json',obj)
            print(digest(obj))
        return
    audit=read(a.folder/'audit.json')
    require(audit['study']==a.commitment and digest(audit)==a.audit_commitment,'Wrong inventory')
    if a.cmd=='stage':
        write(a.destination,listing.stage(draw,rows,a.slot,a.period))
    elif a.cmd=='clock':
        a.sessions.mkdir(mode=0o700, exist_ok=True)
        path,token,earliest=ticket(draw,seal,a.sessions,a.slot,a.period,a.audit_commitment)
        hour.run(path,token,earliest)
    elif a.cmd=='times':
        print(json.dumps(times(draw,seal,a.sessions,a.slot,a.audit_commitment)))
    else:
        report=analyze(draw,seal,audit['inventory'],a.sessions,a.audit_commitment,read(a.scored))
        print(json.dumps(report,indent=2,allow_nan=False))


if __name__=='__main__':
    try:
        main()
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError) as e:
        sys.exit(str(e) if type(e) is ValueError else 'Invalid or unavailable private input')
