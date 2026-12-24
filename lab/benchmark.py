"""Measure geometry changes, not GPU rendering. No window titles saved."""
import argparse
import ctypes as c
import json
import math
from pathlib import Path
import plistlib
import shutil
import statistics
import subprocess as sp
import time

ptr = c.c_void_p
cg = c.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
cf = c.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
cg.CGWindowListCopyWindowInfo.restype = ptr
cf.CFPropertyListCreateData.argtypes = [ptr, ptr, c.c_long, c.c_ulong, ptr]
cf.CFPropertyListCreateData.restype = ptr
cf.CFDataGetLength.argtypes = [ptr]
cf.CFDataGetLength.restype = c.c_long
cf.CFDataGetBytePtr.argtypes = [ptr]
cf.CFDataGetBytePtr.restype = ptr
cf.CFRelease.argtypes = [ptr]


def frames(ids):
    # One WindowServer snapshot prevents mismatched timestamps across columns.
    source = cg.CGWindowListCopyWindowInfo(1, 0)
    if not source:
        return None
    data = cf.CFPropertyListCreateData(None, source, 200, 0, None)
    cf.CFRelease(source)
    if not data:
        return None
    try:
        records = plistlib.loads(c.string_at(cf.CFDataGetBytePtr(data), cf.CFDataGetLength(data)))
    finally:
        cf.CFRelease(data)
    bounds = {r['kCGWindowNumber']: r['kCGWindowBounds'] for r in records}
    if not all(i in bounds for i in ids):
        return None
    return [tuple(bounds[i][k] for k in ('X', 'Y', 'Width', 'Height')) for i in ids]


def cli(*args):
    return json.loads(sp.check_output(['rift-cli', *args], timeout=5))


def workspaces():
    return cli('query', 'workspaces')


def switch(index):
    cli('execute', 'workspace', 'switch', str(index))
    time.sleep(.65)


def overlap(rects):
    return any(a[0]+a[2] > b[0]+1 and max(a[1], b[1]) < min(a[1]+a[3], b[1]+b[3])
               for a, b in zip(rects, rects[1:]))


def measure(manager, args):
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', default='M')
    parser.add_argument('--pairs', type=int, default=5, choices=range(1, 51))
    parser.add_argument('--columns', type=int, default=3, choices=range(2, 6))
    parser.add_argument('--native', action='store_true', help='Use the Lab next-display selector')
    parser.add_argument('--stock', action='store_true', help='Move directly with rift-cli on a clean stock session')
    opts = parser.parse_args(args)
    if opts.native and (opts.stock or manager != 'lab'):
        parser.error('--native requires Lab without --stock')
    if opts.stock and manager != 'brew':
        raise RuntimeError('Use --stock only on Homebrew with companion startup disabled')
    helper = shutil.which('rift-cli' if opts.stock or opts.native else 'riftx')
    if not helper:
        raise RuntimeError('Missing transfer command on PATH')
    if opts.stock and cli('execute','config','get')['settings']['layout']['scrolling'].get('per_display'):
        raise RuntimeError('Stock session has per-display overrides')
    binary = Path('target/MacColumn')
    binary.parent.mkdir(exist_ok=True)
    src = Path('lab/Column.swift')
    if not binary.exists() or binary.stat().st_mtime < src.stat().st_mtime:
        sp.run(['swiftc', str(src), '-o', str(binary)], check=True)
    displays = cli('query','displays')
    screens = {s['uuid']: s['frame']['size']['width'] for s in displays
               if s['is_active_space']}
    if len(screens) != 2 or len(set(screens.values())) != 2:
        raise RuntimeError('Requires two active displays of different widths')
    def move(source):
        if opts.native:
            return [helper, 'execute', 'display', 'move-workspace', '--uuid', 'next']
        if opts.stock:
            target = next(uuid for uuid in screens if uuid != source)
            return [helper, 'execute', 'display', 'move-workspace', '--uuid', target]
        return [helper, 'move']

    start = workspaces()
    original = next((w for w in start if w['name'] == opts.workspace), None)
    if not original or original['windows'] or original['layout_mode'] != 'scrolling':
        raise RuntimeError('Choose an empty Scrolling workspace with --workspace')
    children, results = [], []

    def check():
        w = next((w for w in workspaces() if w['is_focused']), None)
        if not w or w['index'] != original['index'] or any(
                x['id']['pid'] not in {p.pid for p in children} for x in w['windows']):
            raise RuntimeError('Workspace changed during measurement')
        return w

    try:
        switch(original['index'])
        for i in range(opts.columns):
            check()
            children.append(sp.Popen([str(binary.resolve()), str(i)]))
            for _ in range(30):
                time.sleep(.12)
                if len(check()['windows']) == len(children):
                    break
            else:
                raise RuntimeError('Test window did not appear on the benchmark workspace')
        time.sleep(.6)
        windows = sorted(check()['windows'], key=lambda x: x['layout_position']['column'])
        ids = [w['window_server_id'] for w in windows]
        middle = windows[len(windows)//2]['id']
        for _ in range(2 * opts.pairs):
            cli('execute', 'window', 'focus', '--window-id', json.dumps(middle))
            time.sleep(.25)
            before = check()
            last = frames(ids)
            if not last or not any(w['is_focused'] and w['id']==middle for w in before['windows']):
                raise RuntimeError('Missing initial frame or middle focus')
            first, changed, samples, missed, crossed = None, 0, 0, 0, False
            t = time.monotonic()
            with sp.Popen(move(before['display_uuid']), stdout=sp.DEVNULL) as proc:
                while time.monotonic()-t < .65 or proc.poll() is None:
                    current = frames(ids)
                    if current:
                        samples += 1
                        if current != last:
                            changed = round(1000*(time.monotonic()-t), 1)
                            if first is None:
                                first = changed
                            last = current
                        crossed |= overlap(current)
                    else:
                        missed += 1
                    time.sleep(.004)
            after = check()
            target = after['display_uuid']
            if proc.returncode or target == before['display_uuid'] or not changed or frames(ids) != last:
                raise RuntimeError('Transfer failed or did not settle')
            row = dict(manager=manager, first_change_ms=first, native=opts.native,
                       width=screens[target], last_change_ms=changed,
                       overlap=crossed, final_overlap=overlap(last), samples=samples, missed=missed,
                       focus=any(x['is_focused'] and x['id']==middle for x in after['windows']))
            row['widths'] = [rect[2] for rect in last]
            row['gaps'] = [b[0]-a[0]-a[2] for a, b in zip(last, last[1:])]
            # macOS can park multiple offscreen columns at the same edge.
            frame = next(s['frame'] for s in displays if s['uuid'] == target)
            left = frame['origin']['x']
            right = left + screens[target]
            row['x'] = [r[0] - left for r in last]
            row['visible_overlap'] = any(
                min(a[0]+a[2], b[0]+b[2], right) - max(a[0], b[0], left) > 1
                for i, a in enumerate(last) for b in last[i+1:])
            results.append(row)
            print(json.dumps(row), flush=True)
    finally:
        try:
            if check()['display_uuid'] != original['display_uuid']:
                sp.run(move(check()['display_uuid']), check=True, stdout=sp.DEVNULL)
        finally:
            for p in children:
                p.terminate()
                p.wait()
            time.sleep(.6)
            for w in sorted((w for w in start if w['is_active']), key=lambda w:w['is_focused']):
                switch(w['index'])
    for width in sorted(screens.values()):
        times = sorted(r['last_change_ms'] for r in results if r['width']==width)
        print(manager, width, 'median', statistics.median(times), 'p95', times[math.ceil(.95*len(times))-1])
