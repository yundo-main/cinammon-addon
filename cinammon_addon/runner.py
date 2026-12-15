#!/usr/bin/env python3
"""Subprocess execution, pkexec elevation, and background streaming helpers."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Sequence


PROJECT_ROOT = Path(__file__).resolve().parent.parent
HELPER_SCRIPT = PROJECT_ROOT / "scripts" / "privileged-helper.sh"


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def run_sync(
    cmd: Sequence[str],
    timeout: int = 30,
    env: Optional[dict[str, str]] = None,
) -> CommandResult:
    """Run a short command synchronously and return stdout/stderr."""
    try:
        proc = subprocess.run(
            list(cmd),
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return CommandResult(proc.returncode, proc.stdout, proc.stderr)
    except FileNotFoundError as exc:
        return CommandResult(127, "", str(exc))
    except subprocess.TimeoutExpired as exc:
        return CommandResult(124, exc.stdout or "", f"명령 시간 초과 ({timeout}초)")
    except OSError as exc:
        return CommandResult(1, "", str(exc))


def build_privileged_cmd(action: str, *args: str) -> list[str]:
    """Build a pkexec command invoking the allowlisted privileged helper script."""
    if not HELPER_SCRIPT.exists():
        raise FileNotFoundError(f"권한 헬퍼 스크립트를 찾을 수 없습니다: {HELPER_SCRIPT}")
    pkexec = shutil.which("pkexec") or "/usr/bin/pkexec"
    return [pkexec, "/bin/bash", str(HELPER_SCRIPT), action, *args]


def run_async_stream(
    cmd: Sequence[str],
    on_line: Callable[[str], None],
    on_done: Callable[[int], None],
    env: Optional[dict[str, str]] = None,
) -> threading.Thread:
    """Run a command in a background thread, streaming merged output line by line."""

    def _worker() -> None:
        on_line(f"$ {shlex.join(cmd)}\n")
        try:
            proc = subprocess.Popen(
                list(cmd),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                env=env,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                on_line(line)
            rc = proc.wait()
        except FileNotFoundError as exc:
            on_line(f"[오류] 실행 파일을 찾을 수 없습니다: {exc}\n")
            rc = 127
        except OSError as exc:
            on_line(f"[오류] 명령 실행 실패: {exc}\n")
            rc = 1
        on_done(rc)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
    return thread


def find_terminal_command(shell_cmd: str) -> Optional[list[str]]:
    """Find an available desktop terminal emulator to run an interactive command."""
    candidates = [
        ("gnome-terminal", ["gnome-terminal", "--", "bash", "-lc", shell_cmd]),
        ("x-terminal-emulator", ["x-terminal-emulator", "-e", "bash", "-lc", shell_cmd]),
        ("xfce4-terminal", ["xfce4-terminal", "-e", f"bash -lc {shlex.quote(shell_cmd)}"]),
        ("tilix", ["tilix", "-e", f"bash -lc {shlex.quote(shell_cmd)}"]),
        ("konsole", ["konsole", "-e", "bash", "-lc", shell_cmd]),
        ("xterm", ["xterm", "-e", "bash", "-lc", shell_cmd]),
    ]
    for binary, argv in candidates:
        if shutil.which(binary):
            return argv
    return None


def launch_detached(cmd: Sequence[str]) -> bool:
    """Launch a GUI or terminal process detached from the settings window."""
    env = os.environ.copy()
    env.pop("GNOME_TERMINAL_SERVICE", None)
    env.pop("GNOME_TERMINAL_SCREEN", None)
    try:
        subprocess.Popen(
            list(cmd),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )
        return True
    except OSError:
        return False
