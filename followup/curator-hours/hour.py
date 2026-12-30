"""A continuous observer clock. Called by field.py, offline in a POSIX terminal."""
import os
import json
import select
import sys
import time
import termios
import tty
from check import require, fields, number, array

SEC = 1_000_000_000
LIMIT = 3600 * SEC
MAX_GAP = 3 * SEC
PHASES = {'p':'prep','r':'review','o':'other'}


def validate(record,token):
    fields(record,'token start_ns ticks')
    require(record['token']==token,'Wrong clock assignment')
    number(record['start_ns'],1)
    ticks=array(record['ticks'])
    require(ticks and ticks[0]==[0,0,'prep'],'Missing start')
    totals=dict.fromkeys(PHASES.values(),0)
    previous=wall=0
    phase='prep'
    for index,tick in enumerate(ticks):
        require(len(array(tick))==3,'Malformed clock')
        mono,actual,key=tick
        number(mono)
        number(actual)
        require(key in totals,'Unknown phase')
        require(index==0 or (previous < mono <= previous + MAX_GAP and actual>=wall),
                'Interrupted clock')
        require(abs(actual-mono)<=SEC,'Wall clock moved')
        require(previous<LIMIT,'Clock continued past cutoff')
        totals[phase]+=min(mono,LIMIT)-previous
        previous,wall,phase=mono,actual,key
    require(previous>=LIMIT, 'Stopped short of one hour')
    seconds={k:v//SEC for k,v in totals.items()}
    for k in sorted(totals,key=lambda k: -(totals[k]%SEC))[:3600-sum(seconds.values())]:
        seconds[k]+=1
    require(sum(seconds.values())==3600,'Duration error')
    return seconds


def run(path,token,earliest):
    require(sys.stdin.isatty() and sys.stdout.isatty(),'Use a local supervised terminal')
    require(not path.exists(),'Slot already started. Do not repeat it.')
    require(time.time_ns() >= earliest,'Break still in progress')
    print(f"Slot {token['slot']}  ·  period {token['period']}  ·  {token['arm']}")
    print("Observer controls   p preparation   r review   o other   q stop and exclude")
    print("Keep this clock running. Stop the curator at the bell, even if nothing was selected.")
    require(input('Press Enter to start before any setup. ')=='','Start canceled')
    fd=sys.stdin.fileno()
    old=termios.tcgetattr(fd)
    # A closed or crashed session leaves an unusable marker. Never resume it.
    with path.open('x', encoding='utf-8') as out:
        out.write('{}\n')
        out.flush()
        os.fsync(out.fileno())
        try:
            tty.setcbreak(fd)
            start=time.monotonic_ns()
            epoch=time.time_ns()
            require(epoch>=earliest,'Wall clock moved')
            phase='prep'
            ticks=[[0,0,phase]]
            previous=last_printed=0
            print('START  ·  preparation',flush=True)
            while True:
                ready=select.select([fd],[],[],min(0.5,(LIMIT-previous)/SEC))[0]
                key=os.read(fd,1) if ready else None
                now=time.monotonic_ns()-start
                wall=time.time_ns()-epoch
                require(0<now-previous<=MAX_GAP and abs(now-wall)<=SEC,
                        'Interrupted clock. Stop work and exclude both periods.')
                if now>=LIMIT:
                    print('\a\nSTOP WORK  ·  one hour reached',flush=True)
                    ticks.append([now,wall,phase])
                    break
                if key is not None:
                    require(key not in (b'',b'q',b'Q',b'\x04'),'Stopped early. Exclude both periods.')
                    phase=PHASES.get(key.decode('ascii','ignore').lower(),phase)
                ticks.append([now,wall,phase])
                previous=now
                left=(LIMIT-now+SEC-1)//SEC
                if last_printed!=left or key is not None:
                    print(f'\r{left//60:02d}:{left%60:02d} remaining   {phase:<8}',end='',flush=True)
                    last_printed=left
        finally:
            termios.tcsetattr(fd,termios.TCSADRAIN,old)
        record=dict(token=token,start_ns=epoch,ticks=ticks)
        validate(record,token)
        out.seek(0)
        json.dump(record,out,separators=(',',':'))
        out.truncate()
        out.flush()
        os.fsync(out.fileno())
    validate(json.loads(path.read_bytes()),token)
    print('Clock saved privately.' + (' Begin the fixed break.' if token['period']==1 else ''))
