"""Optional session bindings for Lab. Never write fork-only options to Homebrew's TOML."""
import json
import shutil
import subprocess as sp
import time

DIRECTIONS = ("left", "right", "up", "down")


def settings(native):
    helper = shutil.which("riftx")
    if not helper:
        raise RuntimeError("riftx is required for the fallback bindings")
    values = {"settings.layout.focus_include_floating": native,
              "settings.layout.focus_wrap": False,
              "settings.layout.focus_lock_fullscreen": native}
    for direction in DIRECTIONS:
        values["keys.Ctrl + Alt + Cmd + " + direction.title()] = (
            {"move_focus": direction} if native else {"exec": f"{helper} arrow {direction}"})
    return values


def read_mode():
    cfg = json.loads(sp.check_output(["rift-cli", "execute", "config", "get"], timeout=5))
    layout = cfg["settings"]["layout"]
    for native in (False, True):
        for path, value in settings(native).items():
            if path.startswith("keys."):
                key = "Arrow" + path.split()[-1]
                if not any(k["key_code"] == key and k["modifiers"] == 252 and command == value
                           for k, command in cfg["keys"]):
                    break
            elif layout.get(path.split(".")[-1]) != value:
                break
        else:
            return native
    raise RuntimeError("Expected the Lab focus settings and matching Ctrl+Alt+Cmd arrow bindings")


def configure(native):
    previous = read_mode()
    if previous == native:
        return
    original = settings(previous)
    changed = []

    def update(key, value):
        sp.run(["rift-cli", "execute", "config", "set", key, json.dumps(value)],
               timeout=5, check=True, stdout=sp.DEVNULL)

    try:
        for key, value in settings(native).items():
            if value != original[key]:
                changed.append(key)
                update(key, value)
        time.sleep(.4)
        if read_mode() != native:
            raise RuntimeError("Unexpected focus mode")
    except (Exception, KeyboardInterrupt):
        for key in reversed(changed):
            update(key, original[key])
        raise
