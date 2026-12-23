"""Test the opt-in launcher with a simulated clock and a local stand-in CLI."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import five_hours as timer


def test_dry_run(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["five_hours.py"])
    monkeypatch.setattr(timer, "run_once", lambda *_: pytest.fail("launched a job"))
    assert timer.main() is None
    assert "Preview only" in capsys.readouterr().out


def test_cadence(monkeypatch):
    now = 0
    starts = []

    def sleep(seconds):
        nonlocal now
        now += seconds

    def execute(cmd):
        starts.append(now)
        if len(starts) == 4:
            raise KeyboardInterrupt()
        sleep([121, 300, 20000][len(starts) - 1])
        return 1

    monkeypatch.setattr(
        timer, "time", SimpleNamespace(sleep=sleep, monotonic=lambda: now)
    )
    monkeypatch.setattr(timer, "run_once", execute)
    with pytest.raises(KeyboardInterrupt):
        timer.loop([])
    assert starts == [18000, 36000, 54000, 92000]


@pytest.mark.skipif(os.name != "posix", reason="POSIX launcher")
def test_once_and_lock(monkeypatch, tmp_path):
    import fcntl

    # No model call. Simulate a nonzero exit and check job input.
    script = tmp_path / "codex"
    script.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > flags\ncat > prompt\nexit 3\n')
    script.chmod(0o700)
    (tmp_path / ".git").mkdir()
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setattr(timer, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["five_hours.py", "--once", "--model", "sample"])
    assert timer.main() == 3
    assert (tmp_path / "flags").read_text().splitlines() == timer.command("sample")[1:]
    assert (tmp_path / "prompt").read_bytes() == timer.PROMPT.read_bytes()
    with Path(tmp_path / ".five-hours.lock").open() as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(SystemExit, match="2"):
            timer.main()
