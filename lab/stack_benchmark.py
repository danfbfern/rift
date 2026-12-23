"""Compare horizontal and vertical stacks with five disposable app windows."""
from contextlib import contextmanager
import json
from pathlib import Path
import statistics
import subprocess as sp
import time

from benchmark import cli, frames, switch, workspaces


def style(value):
    cli('execute', 'config', 'set', 'settings.layout.stack.style',
        json.dumps(value))
    time.sleep(.45)
    assert cli('execute', 'config', 'get')['settings']['layout']['stack']['style'] == value


@contextmanager
def editable_style():
    # Lab overrides take precedence over IPC edits. Suspend just this setting.
    path = Path.home() / '.config/rift/lab.toml'
    text = path.read_bytes() if path.is_file() else b''
    header = b'[settings.layout.stack]\n'
    line = header + b'style = "accordion"'
    if line not in text:
        yield
        return
    temporary = text.replace(line, header + b'# style temporarily suspended by benchmark-stack', 1)
    try:
        path.write_bytes(temporary)
        cli('execute', 'config', 'reload')
        time.sleep(.6)
        yield
    finally:
        if path.read_bytes() != temporary:
            raise RuntimeError('Overlay edited during benchmark. Check the stack style in lab.toml')
        path.write_bytes(text)
        cli('execute', 'config', 'reload')


def main():
    with editable_style():
        measure()


def measure():
    for source, binary in [('Column', 'MacColumn'), ('FocusProbe', 'FocusProbe')]:
        src = Path(f'lab/{source}.swift')
        out = Path(f'target/{binary}')
        if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
            sp.run(['swiftc', '-O', str(src), '-o', str(out)], check=True)
    start = workspaces()
    target = next(w for w in start if w['name'] == 'M')
    if target['windows'] or target['layout_mode'] != 'scrolling':
        raise RuntimeError('Requires empty scrolling M')
    stack = cli('execute', 'config', 'get')['settings']['layout']['stack']
    original = stack['style']
    offset = stack['stack_offset']
    index = target['index']
    apps = []

    def fixture():
        w = next(w for w in workspaces() if w['is_focused'])
        if w['index'] != index or {v['id']['pid'] for v in w['windows']} != {p.pid for p in apps}:
            raise RuntimeError('Fixture lost focus or membership')
        return w['windows']

    def layout(mode):
        cli('execute', 'workspace', 'set-layout', mode, '--workspace-id', str(index))

    try:
        switch(index)
        fixture()
        style('cascade')
        layout('stack')
        for i in range(5):
            apps.append(sp.Popen(['target/MacColumn', str(i)]))
            time.sleep(.5)
        for axis, directions in enumerate([('right','left'), ('down','up')]):
            style('cascade')
            if axis:
                fixture()
                cli('execute', 'layout', 'toggle-orientation')
                time.sleep(.5)
            wins = fixture()
            rects = frames([w['window_server_id'] for w in wins])
            ordered = [w for _, w in sorted(zip(rects, wins), key=lambda pair: pair[0][axis])]
            ids = [w['window_server_id'] for w in ordered]
            pids = [w['id']['pid'] for w in ordered]
            for mode in ('cascade', 'accordion'):
                style(mode)
                fixture()
                cli('execute', 'window', 'focus', '--window-id', json.dumps(ordered[0]['id']))
                time.sleep(.4)
                samples = []
                spans = set()
                pos = 0
                for dest in [1,2,3,4,3,2,1,0]*4:
                    direction = directions[int(dest < pos)]
                    samples.append(float(sp.check_output(['target/FocusProbe', str(pids[pos]),
                                                          str(pids[dest]), direction], timeout=3)))
                    time.sleep(.14)
                    bounds = frames(ids)
                    coords = [r[axis] for r in bounds]
                    expected = [i if mode == 'cascade' else (i-dest if abs(i-dest)==1 else 0)
                                for i in range(5)]
                    for x, e in zip(coords, expected):
                        assert abs(x-coords[dest]-(e-expected[dest])*offset) <= 1, (mode,dest,bounds)
                    spans.add(bounds[dest][axis+2])
                    pos = dest
                print(mode, directions, len(samples), 'median ms', round(statistics.median(samples), 2),
                      'p95', round(sorted(samples)[-2], 2), 'focused spans', sorted(spans), flush=True)
    finally:
        for app in apps:
            app.terminate()
        time.sleep(.6)
        try:
            layout(target['layout_mode'])
            style(original)
        finally:
            for w in sorted((w for w in start if w['is_active']), key=lambda w: w['is_focused']):
                switch(w['index'])


if __name__ == '__main__':
    main()
