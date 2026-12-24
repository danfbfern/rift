"""Measure native directional focus and verify edge and joined-row behaviour."""
import json
import math
from pathlib import Path
import subprocess as sp
import statistics
import time

from benchmark import cli, switch, workspaces



def measure(rounds):
    if not 1 <= rounds <= 10:
        raise ValueError("Choose 1 to 10 rounds")
    for source, binary in (("Column", "MacColumn"), ("FocusProbe", "FocusProbe")):
        path = Path("target") / binary
        src = Path("lab") / (source + ".swift")
        if not path.exists() or path.stat().st_mtime < src.stat().st_mtime:
            sp.run(["swiftc", "-O", str(src), "-o", str(path)], check=True)
    cfg = cli("execute", "config", "get")
    layout = cfg["settings"]["layout"]
    if not layout.get("focus_include_floating") or layout.get("focus_wrap") or not layout.get("focus_lock_fullscreen"):
        raise RuntimeError("Enable non-wrapping native focus and fullscreen lock in lab.toml")
    for direction in ("left", "right", "up", "down"):
        if not any(k["key_code"] == "Arrow" + direction.title() and k["modifiers"] == 252
                   and cmd == {"move_focus": direction} for k, cmd in cfg["keys"]):
            raise RuntimeError("Expected direct Ctrl+Alt+Cmd arrow bindings")
    start = workspaces()
    original = next(w for w in start if w["name"] == "M")
    if original["windows"] or original["layout_mode"] != "scrolling":
        raise RuntimeError("Requires an empty Scrolling workspace M")
    children = []
    times = []

    def current():
        w = next(w for w in workspaces() if w["is_focused"])
        if w["index"] != original["index"] or any(
                x["id"]["pid"] not in {p.pid for p in children} for x in w["windows"]):
            raise RuntimeError("Unexpected workspace or window")
        return w["windows"]

    def focused():
        return next(x["id"]["pid"] for x in current() if x["is_focused"])

    def step(i, j, direction):
        if focused() != order[i]:
            raise RuntimeError("Unexpected focus before " + direction)
        ms = float(sp.check_output(["target/FocusProbe", str(order[i]), str(order[j]), direction],
                                   timeout=3))
        time.sleep(.075)
        if focused() != order[j]:
            raise RuntimeError("Unexpected focus after " + direction)
        return ms

    try:
        switch(original["index"])
        for i in range(4):
            current()
            args = ["--fixed"] if i >= 2 else []
            children.append(sp.Popen([str(Path("target/MacColumn").resolve()), *args, str(i)]))
            time.sleep(.65)
        windows = current()
        tiles = sorted((x for x in windows if not x["is_floating"]),
                       key=lambda x: x["layout_position"]["column"])
        panels = sorted(x["id"]["pid"] for x in windows if x["is_floating"])
        if len(tiles) != 2 or len(panels) != 2:
            raise RuntimeError("Expected two tiled and two floating windows")
        order = [x["id"]["pid"] for x in tiles] + panels
        cli("execute", "window", "focus", "--window-id", json.dumps(tiles[0]["id"]))
        time.sleep(.35)
        for trial in range(2 * rounds + 1):
            step(0, 0, "left")
            latencies = [step(i, i+1, "right") for i in range(3)]
            step(3, 3, "right")
            latencies.extend(step(i, i-1, "left") for i in (3, 2, 1))
            if trial:
                times.extend(latencies)
                print(json.dumps(["native", latencies]), flush=True)
        print("native", len(times), statistics.median(times), sorted(times)[math.ceil(len(times)*.95)-1])

        cli("execute", "layout", "join-window", "right")
        time.sleep(.5)
        rows = sorted((x for x in current() if not x["is_floating"]),
                      key=lambda x: x["layout_position"]["row"])
        if [x["layout_position"]["row"] for x in rows] != [0, 1]:
            raise RuntimeError("Could not join the two tiles")
        order = [x["id"]["pid"] for x in rows] + panels
        cli("execute", "window", "focus", "--window-id", json.dumps(rows[0]["id"]))
        time.sleep(.35)
        for args in [(0, 2, "right"), (2, 0, "left"), (0, 1, "down"),
                     (1, 2, "right"), (2, 1, "left"), (1, 0, "up")]:
            step(*args)
        print("Joined rows passed")
        sp.run(["rift-cli", "execute", "window", "toggle-fullscreen-within-gaps"], check=True)
        time.sleep(.5)
        try:
            step(0, 0, "down")
            step(0, 0, "right")
        finally:
            if focused() == order[0]:
                sp.run(["rift-cli", "execute", "window", "toggle-fullscreen-within-gaps"], check=True)
        print("Fullscreen guard passed")
    finally:
        for p in children:
            p.terminate()
            p.wait()
        time.sleep(.6)
        for w in sorted((w for w in start if w["is_active"]), key=lambda w: w["is_focused"]):
            switch(w["index"])
