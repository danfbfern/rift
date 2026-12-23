"""One manager at a time. Never force-quit a manager or unload a service."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import time

HOME = Path.home()
LAB = HOME / "Applications/Rift Lab.app"
BREW = Path(os.getenv("RIFT_BREW_APP", str(HOME / "Applications/Rift.app"))).resolve()
APPS = {"brew": BREW, "lab": LAB}
BINARIES = {"lab": LAB / "Contents/MacOS/RiftLab", "brew": BREW / "Contents/MacOS/rift"}
LABELS = {"lab": "Rift Lab", "brew": "Homebrew Rift"}
SAVE = HOME / ".rift/layout.ron"


def running():
    paths = {str(path): name for name, path in BINARIES.items()}
    managers = []
    for line in sp.check_output(["ps", "-ww", "-axo", "command="], text=True).splitlines():
        for path, name in paths.items():
            if line == path or line.startswith(path + " "):
                args = line[len(path):].strip().split()
                if not any(flag in args for flag in ("--recover-windows", "--settings", "--lab-probe")):
                    managers.append(name)
    if len(managers) > 1:
        raise RuntimeError("Multiple managers detected. Check running apps.")
    return managers[0] if managers else None


def query():
    try:
        return json.loads(sp.check_output(["rift-cli", "query", "workspaces"],
                                          timeout=2, stderr=sp.DEVNULL))
    except (sp.SubprocessError, ValueError):
        return None


def ready(name):
    until = time.monotonic() + 10
    while time.monotonic() < until:
        if running() == name and query():
            return True
        time.sleep(.15)
    return False


def preflight(name):
    app = APPS[name]
    if not app.is_dir():
        raise RuntimeError(f"Missing {app}. Check install or run ./rift-lab build.")
    if name == "brew" and not (app / "Contents/MacOS/rift").is_file():
        raise RuntimeError("Homebrew Rift executable not found")
    if name == "lab":
        sp.run(["codesign", "--verify", "--strict", str(app)], check=True)
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "probe"
            sp.run(["open", "-n", "--stdout", str(report), str(app),
                    "--args", "--lab-probe"], check=True, timeout=10)
            for _ in range(100):
                if report.is_file() and report.stat().st_size:
                    break
                time.sleep(.05)
            time.sleep(.15)
            if report.read_text().strip() != "manager accessibility=true":
                raise RuntimeError("Check Accessibility for ~/Applications/Rift Lab.app")


def launch(name):
    if running() or query() is not None:
        raise RuntimeError("Another instance is active. Refusing to launch.")
    args = ["open", str(APPS[name])]
    if SAVE.is_file():
        args.extend(["--args", "--restore"])
    sp.run(args, check=True, timeout=8)
    if not ready(name):
        raise RuntimeError(f"{name} did not become ready")


def restore_displays(before):
    # A restored hidden workspace can land on a different monitor.
    def select(w):
        sp.run(["rift-cli", "execute", "workspace", "switch", str(w["index"])],
               check=True, timeout=4, stdout=sp.DEVNULL)
        time.sleep(.4)

    time.sleep(1)
    current = query() or []
    if [w["name"] for w in current] != [w["name"] for w in before]:
        print("Workspace list changed, skipping display repair", file=sys.stderr)
        return
    active = [w for w in before if w["is_active"]]
    displays = {w["display_uuid"] for w in current if w["is_active"]}
    if displays != {w["display_uuid"] for w in active}:
        print("Display list changed, skipping display repair", file=sys.stderr)
        return
    moved = False
    try:
        for w, actual in zip(before, current):
            if w["display_uuid"] != actual["display_uuid"]:
                moved = True
                select(w)
                if not any(x["is_focused"] and x["name"] == w["name"] for x in query() or []):
                    raise RuntimeError("Cannot confirm selected workspace")
                sp.run(["rift-cli", "execute", "display", "move-workspace", "--uuid", w["display_uuid"]],
                       check=True, timeout=4, stdout=sp.DEVNULL)
                time.sleep(.5)
    finally:
        if moved or any((a["is_active"], a["is_focused"]) != (b["is_active"], b["is_focused"])
                        for a,b in zip(before,current)):
            for w in sorted(active, key=lambda x:x["is_focused"]):
                select(w)


def switch(old, new):
    if old == new:
        if not ready(old):
            raise RuntimeError("Manager is present but unresponsive")
        return
    preflight(new)
    if old:
        before = query()
        if running() != old or not before:
            raise RuntimeError("Manager changed or IPC unavailable")
        previous = SAVE.stat().st_mtime_ns if SAVE.exists() else None
        # The server can close IPC before sending a reply. Require both
        # process exit and a fresh snapshot instead of trusting the CLI status.
        with sp.Popen(["rift-cli", "execute", "save-and-exit"]) as cli:
            try:
                for _ in range(100):
                    if not running():
                        break
                    time.sleep(.1)
            finally:
                # Only release our waiting CLI child. Never signal the manager.
                if cli.poll() is None:
                    cli.terminate()
        if running():
            raise RuntimeError("Manager still running. No second launch.")
        if not SAVE.exists() or SAVE.stat().st_mtime_ns == previous:
            raise RuntimeError("Missing updated layout snapshot. Check ~/.rift/layout.ron")
        shutil.copy2(SAVE, SAVE.with_name(f"lab-before-{new}.ron"))
    try:
        launch(new)
        if old:
            restore_displays(before)
    except Exception:
        if old and not running() and query() is None:
            print(f"Restoring {old}", file=sys.stderr)
            launch(old)
        raise


def describe(name):
    if not name:
        return "No active Rift manager"
    version = sp.check_output([str(BINARIES[name]), "--version"], text=True, timeout=4)
    return f"{LABELS[name]} {version.strip().removeprefix('rift ')}"


def choose(old):
    if not sys.stdin.isatty():
        raise RuntimeError("Specify rift-lab switch lab or rift-lab switch brew")
    try:
        if not old:
            choice = input("Start lab or brew? [Enter to stay idle] ").strip().lower()
            if choice and choice not in APPS:
                raise RuntimeError("Expected lab or brew")
            return choice or None
        target = "brew" if old == "lab" else "lab"
        answer = input(f"Switch to {describe(target)}? [y/N] ").strip().lower()
        return target if answer in ("y", "yes") else None
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("build", "version", "switch", "benchmark", "benchmark-resize", "benchmark-focus", "benchmark-stack"):
        raise RuntimeError("Run ./rift-lab help")
    action = sys.argv[1]
    if action == "switch" and len(sys.argv) > 2:
        if len(sys.argv) != 3 or sys.argv[2] not in APPS:
            raise RuntimeError("Usage: rift-lab switch [lab|brew]")
    elif action not in ("benchmark", "benchmark-resize") and len(sys.argv) != 2:
        raise RuntimeError("Unexpected arguments")
    if not shutil.which("rift-cli"):
        raise RuntimeError("rift-cli is required on PATH")
    if action in ("version", "switch"):
        seen = running()
        if not seen and query() is not None:
            raise RuntimeError("Unknown Rift instance")
        print(describe(seen))
        if action == "version":
            return
        # A waiting prompt must not hold the lifecycle lock.
        target = sys.argv[2] if len(sys.argv) == 3 else choose(seen)
        if not target:
            return
    lock_dir = HOME / "Library/Caches/io.github.danfbfern.riftlab"
    lock_dir.mkdir(parents=True, exist_ok=True)
    with (lock_dir / "manager.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old = running()
        if not old and query() is not None:
            raise RuntimeError("Unknown Rift instance. Refusing to switch.")
        if action == "build":
            if old == "lab":
                raise RuntimeError("Run rift-lab switch brew before replacing a live Lab app.")
            sp.run(["bash", "lab/build.sh"], check=True)
            preflight("lab")
            print("Signed Lab manager has Accessibility access")
            return
        if action == "benchmark-stack":
            if old != "lab" or not ready(old):
                raise RuntimeError("Start Lab before testing stacks")
            from stack_benchmark import main as compare_stacks
            compare_stacks()
            return
        if action == "benchmark-focus":
            if old != "lab" or not ready(old):
                raise RuntimeError("Start Lab before testing focus")
            from focus_benchmark import measure
            measure(5)
            return
        if action == "benchmark-resize":
            if not old or not ready(old):
                raise RuntimeError("Start a manager first")
            from resize_benchmark import run
            run(old, sys.argv[2:])
            return
        if action == "benchmark":
            if not old or not ready(old):
                raise RuntimeError("Start a manager first")
            from benchmark import measure
            measure(old, sys.argv[2:])
            return
        if old != seen:
            raise RuntimeError("Active manager changed. Run rift-lab switch again.")
        switch(old, target)
        if running() != target or not query():
            raise RuntimeError("Cannot verify requested manager")
        if old != target:
            print(describe(target))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, sp.SubprocessError) as error:
        sys.exit(str(error))
