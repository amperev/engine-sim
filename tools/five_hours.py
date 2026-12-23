"""Opt-in foreground timer for an awake POSIX workstation. No cloud wake API."""

import argparse
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "tools/next_run.md"
INTERVAL = 5 * 3600
TIMEOUT = INTERVAL - 20 * 60


def command(model):
    result = ["codex", "exec", "--sandbox", "workspace-write", "--ephemeral"]
    if model:
        result.extend(["--model", model, "-c", 'model_reasoning_effort="high"'])
    return [*result, "-"]


def run_once(argv):
    """Keep the timer and agent in separate process groups so Ctrl+C stops both."""
    with PROMPT.open("rb") as source:
        task = subprocess.Popen(argv, cwd=ROOT, stdin=source, start_new_session=True)
        try:
            return task.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            print("Reached the wall-clock limit. Check the working tree.", flush=True)
            return 124
        finally:
            if task.poll() is None:
                os.killpg(task.pid, signal.SIGTERM)
                try:
                    task.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(task.pid, signal.SIGKILL)
                    task.wait()


def loop(argv):
    """Sleep before the first run. Skip missed starts instead of catching up."""
    remaining = INTERVAL
    while True:
        time.sleep(remaining)
        start = time.monotonic()
        code = run_once(argv)
        print(f"Run exited with {code}. Next attempt in the next window.", flush=True)
        remaining = INTERVAL - (time.monotonic() - start)
        if remaining <= 0:
            remaining = INTERVAL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--once", action="store_true", help="run one agent now")
    modes.add_argument(
        "--loop",
        action="store_true",
        help="wait five hours, run, repeat every five hours",
    )
    parser.add_argument(
        "--model", help="optional Codex model ID available to your account"
    )
    args = parser.parse_args()
    argv = command(args.model)
    if not args.once and not args.loop:
        print("Preview only. No agent started.", argv)
        print(PROMPT.read_text(encoding="utf8"))
        return
    if os.name != "posix" or not (ROOT / ".git").exists() or not shutil.which("codex"):
        parser.error(
            "Use a trusted Git checkout on Linux or macOS with Codex CLI installed and signed in."
        )
    import fcntl

    with ROOT.joinpath(".five-hours.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Another timer or run is active in this checkout.")
        if args.once:
            return run_once(argv)
        print(
            "First run in five hours. Keep this host awake. Ctrl+C stops the timer.",
            flush=True,
        )
        loop(argv)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
