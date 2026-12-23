"""Measure command dispatch to last observed WindowServer change on temporary windows."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import time

from benchmark import cli, frames, overlap, switch, workspaces

COMMANDS = {
    'grow': ['window', 'resize-grow'],
    'shrink': ['window', 'resize-shrink'],
    'preset': ['layout', 'switch-preset-column-width'],
    'balance': ['layout', 'balance'],
}


def measure(mode, name, count, rounds):
    start = workspaces()
    ws = next(w for w in start if w['name'] == name)
    if ws['windows'] or ws['layout_mode'] != 'scrolling':
        raise RuntimeError('Choose an empty scrolling workspace')
    children = []
    binary = Path('target/MacColumn')
    binary.parent.mkdir(exist_ok=True)
    if not binary.exists() or binary.stat().st_mtime < Path('lab/Column.swift').stat().st_mtime:
        sp.run(['swiftc','lab/Column.swift','-o',str(binary)], check=True)

    def check():
        w = next(w for w in workspaces() if w['is_focused'])
        if w['name'] != name or any(x['id']['pid'] not in {p.pid for p in children} for x in w['windows']):
            raise RuntimeError('Workspace changed')
        return w['windows']

    try:
        switch(ws['index'])
        for i in range(count):
            check()
            children.append(sp.Popen([str(binary.resolve()), str(i)]))
            for _ in range(40):
                time.sleep(.1)
                if len(check()) == i+1:
                    break
            else:
                raise RuntimeError('Missing temporary window')
        time.sleep(.6)
        windows = sorted(check(), key=lambda w: w['layout_position']['column'])
        ids = [w['window_server_id'] for w in windows]
        selected = windows[1]['id']
        cli('execute','window','focus','--window-id',json.dumps(selected))
        time.sleep(.4)
        initial = frames(ids)
        if not initial:
            raise RuntimeError('Missing geometry')
        print('initial',initial,flush=True)
        for i in range(rounds):
            for op, args in COMMANDS.items():
                if mode == 'stock' and i < rounds-1 and op in ('preset','balance'):
                    continue
                if not any(w['is_focused'] and w['id']==selected for w in check()):
                    raise RuntimeError('Focus changed')
                command = ['riftx',op] if mode == 'companion' else ['rift-cli','execute',*args]
                last = frames(ids)
                start_time = time.monotonic()
                changed = None
                crossed = False
                peak_overlap = extra_gap = 0
                gaps = [b[0]-a[0]-a[2] for a,b in zip(initial,initial[1:])]
                with sp.Popen(command,stdout=sp.DEVNULL) as proc:
                    while time.monotonic()-start_time < .5 or proc.poll() is None:
                        current = frames(ids)
                        if current and current != last:
                            changed = round((time.monotonic()-start_time)*1000,1)
                            last = current
                            crossed |= overlap(last)
                            for gap,a,b in zip(gaps,last,last[1:]):
                                distance = b[0]-a[0]-a[2]
                                peak_overlap = max(peak_overlap, -distance)
                                extra_gap = max(extra_gap, distance-gap)
                        time.sleep(.004)
                if proc.returncode or not last or frames(ids)!=last:
                    raise RuntimeError('Command failed or unstable geometry')
                row = dict(mode=mode, count=count, op=op, ms=changed, overlap=crossed,
                           peak_overlap=peak_overlap, extra_gap=extra_gap,
                           final_overlap=overlap(last), widths=[r[2] for r in last],
                           restored=all(abs(a[2]-b[2])<=2 for a,b in zip(initial,last)),
                           focus=any(w['is_focused'] and w['id']==selected for w in check()))
                print(json.dumps(row),flush=True)
    finally:
        for p in children:
            p.terminate()
            p.wait()
        time.sleep(.6)
        for w in sorted((w for w in start if w['is_active']), key=lambda w:w['is_focused']):
            switch(w['index'])


def run(manager, argv):
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['stock','companion','native'])
    parser.add_argument('--rounds',type=int,default=10,choices=range(1,31))
    args = parser.parse_args(argv)
    if args.mode == 'stock' and manager != 'brew':
        raise RuntimeError('Stock measurements require Homebrew Rift')
    if args.mode == 'native' and manager != 'lab':
        raise RuntimeError('Native measurements require Lab')
    for name,count in [('M',2),('3',3)]:
        measure(args.mode,name,count,args.rounds)
