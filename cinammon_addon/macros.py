#!/usr/bin/env python3
"""Macro key storage, Cinnamon shortcut synchronization, and execution engine."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from . import keybindings
from .runner import PROJECT_ROOT, build_privileged_cmd, launch_detached, run_sync

CONFIG_DIR = Path.home() / ".config" / "cinammon-addon"
MACROS_FILE = CONFIG_DIR / "macros.json"
REPEAT_PID_DIR = CONFIG_DIR / "repeat-pids"
MACRO_BINDING_PREFIX = "cinammon-addon-macro-"
MACRO_RUNNER_SCRIPT = PROJECT_ROOT / "scripts" / "run-macro.py"

ACTION_TYPES = (
    ("text", "텍스트 붙여넣기 (한글/영문/멀티라인, 추천)"),
    ("keys", "키 조합 시퀀스 (예: ctrl+a, ctrl+c)"),
    ("repeat", "토글 자동 반복 키 입력 (한 번 누르면 시작 / 다시 누르면 정지)"),
    ("command", "명령어 / 프로그램 실행"),
)


@dataclass
class MacroEntry:
    macro_id: str
    name: str
    shortcut: str
    action_type: str  # "text", "keys", "command"
    payload: str
    delay_ms: int = 80
    enabled: bool = True

    @property
    def binding_id(self) -> str:
        safe = re.sub(r"[^A-Za-z0-9_-]", "", self.macro_id)
        return f"{MACRO_BINDING_PREFIX}{safe}"


@dataclass
class MacroToolStatus:
    xdotool_installed: bool
    xclip_installed: bool


def get_tool_status() -> MacroToolStatus:
    return MacroToolStatus(
        xdotool_installed=shutil.which("xdotool") is not None,
        xclip_installed=shutil.which("xclip") is not None,
    )


def build_install_macro_tools_cmd() -> list[str]:
    return build_privileged_cmd("install-macro-tools")


def new_macro_id() -> str:
    return uuid.uuid4().hex[:8]


def load_macros(config_file: Path = MACROS_FILE) -> list[MacroEntry]:
    if not config_file.exists():
        return []
    try:
        raw = json.loads(config_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    items = raw.get("macros", []) if isinstance(raw, dict) else []
    macros: list[MacroEntry] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        mid = str(entry.get("macro_id") or new_macro_id())
        action_type = str(entry.get("action_type", "text"))
        if action_type not in ("text", "keys", "repeat", "command"):
            action_type = "text"
        try:
            delay_ms = max(0, min(5000, int(entry.get("delay_ms", 80))))
        except (TypeError, ValueError):
            delay_ms = 80
        macros.append(
            MacroEntry(
                macro_id=mid,
                name=str(entry.get("name", "새 매크로")),
                shortcut=str(entry.get("shortcut", "")),
                action_type=action_type,
                payload=str(entry.get("payload", "")),
                delay_ms=delay_ms,
                enabled=bool(entry.get("enabled", True)),
            )
        )
    return macros


def save_macros(macros: list[MacroEntry], config_file: Path = MACROS_FILE) -> None:
    config_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": 1, "macros": [asdict(m) for m in macros]}
    config_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_macro_runner_command(macro_id: str, runner_script: Path = MACRO_RUNNER_SCRIPT) -> str:
    py = shutil.which("python3") or sys.executable or "/usr/bin/python3"
    return f"{shlex.quote(py)} {shlex.quote(str(runner_script.resolve()))} {shlex.quote(macro_id)}"


def sync_macros_to_cinnamon(
    macros: list[MacroEntry],
    runner_script: Path = MACRO_RUNNER_SCRIPT,
) -> tuple[bool, str]:
    desired: list[keybindings.CustomBinding] = []
    for m in macros:
        if not m.enabled or not m.shortcut.strip():
            continue
        desired.append(
            keybindings.CustomBinding(
                binding_id=m.binding_id,
                name=f"[매크로] {m.name}",
                command=build_macro_runner_command(m.macro_id, runner_script=runner_script),
                bindings=[m.shortcut.strip()],
            )
        )
    return keybindings.sync_prefixed_bindings(MACRO_BINDING_PREFIX, desired)


def parse_key_sequence(payload: str) -> list[tuple[str, str]]:
    """Parse a multi-step key sequence specification into ('key'|'delay', value) steps.

    Supports newline or comma separated tokens, e.g.:
        ctrl+a, delay:100, ctrl+c
    """
    steps: list[tuple[str, str]] = []
    for raw_line in payload.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        for token in line.split(","):
            tok = token.strip()
            if not tok:
                continue
            m = re.match(r"^delay\s*[:=]\s*(\d+)$", tok, re.IGNORECASE)
            if m:
                steps.append(("delay", m.group(1)))
            else:
                steps.append(("key", tok))
    return steps


def _get_clipboard_text() -> Optional[str]:
    if not shutil.which("xclip"):
        return None
    res = run_sync(["xclip", "-o", "-selection", "clipboard"], timeout=3)
    return res.stdout if res.ok else None


def _set_clipboard_text(text: str) -> bool:
    if not shutil.which("xclip"):
        return False
    try:
        proc = subprocess.run(
            ["xclip", "-i", "-selection", "clipboard"],
            input=text,
            text=True,
            timeout=3,
            check=False,
        )
        return proc.returncode == 0
    except OSError:
        return False


def _notify(title: str, body: str) -> None:
    if shutil.which("notify-send"):
        launch_detached(["notify-send", "-t", "1200", "-i", "input-keyboard", title, body])


def _safe_id(macro_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", macro_id) or "macro"


def get_repeat_pid_file(macro_id: str, pid_dir: Path = REPEAT_PID_DIR) -> Path:
    return pid_dir / f"{_safe_id(macro_id)}.pid"


def _is_repeat_worker_pid(pid: int, macro_id: str) -> bool:
    if pid <= 0:
        return False
    cmdline_path = Path(f"/proc/{pid}/cmdline")
    if not cmdline_path.is_file():
        return False
    try:
        raw = cmdline_path.read_bytes().decode("utf-8", errors="ignore")
        return "run-macro.py" in raw and "--repeat-worker" in raw and macro_id in raw
    except OSError:
        return False


def get_running_repeat_pid(macro_id: str, pid_dir: Path = REPEAT_PID_DIR) -> Optional[int]:
    pid_file = get_repeat_pid_file(macro_id, pid_dir=pid_dir)
    if not pid_file.is_file():
        return None
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    if _is_repeat_worker_pid(pid, macro_id):
        return pid
    pid_file.unlink(missing_ok=True)
    return None


def stop_repeat_macro(macro_id: str, pid_dir: Path = REPEAT_PID_DIR) -> tuple[bool, str]:
    pid_file = get_repeat_pid_file(macro_id, pid_dir=pid_dir)
    pid = get_running_repeat_pid(macro_id, pid_dir=pid_dir)
    if pid is None:
        pid_file.unlink(missing_ok=True)
        return False, "실행 중인 반복 매크로가 없습니다."
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError as exc:
        pid_file.unlink(missing_ok=True)
        return False, f"반복 매크로 정지 실패 (PID {pid}): {exc}"
    pid_file.unlink(missing_ok=True)
    return True, f"반복 매크로를 정지했습니다 (PID {pid})."


def stop_all_repeat_macros(pid_dir: Path = REPEAT_PID_DIR) -> int:
    if not pid_dir.is_dir():
        return 0
    stopped = 0
    for pid_file in sorted(pid_dir.glob("*.pid")):
        macro_id = pid_file.stem
        ok, _ = stop_repeat_macro(macro_id, pid_dir=pid_dir)
        if ok:
            stopped += 1
    return stopped


def toggle_repeat_macro(
    macro: MacroEntry,
    runner_script: Path = MACRO_RUNNER_SCRIPT,
    pid_dir: Path = REPEAT_PID_DIR,
) -> tuple[bool, str]:
    """Toggle a repeating key macro ON (start detached worker) or OFF (stop worker)."""
    existing_pid = get_running_repeat_pid(macro.macro_id, pid_dir=pid_dir)
    if existing_pid is not None:
        ok, msg = stop_repeat_macro(macro.macro_id, pid_dir=pid_dir)
        if ok:
            _notify("매크로 반복 정지", macro.name)
            return True, f"반복 매크로 정지: {macro.name}"
        return False, msg

    if not shutil.which("xdotool"):
        return False, "xdotool이 설치되어 있지 않습니다. 먼저 매크로 도구를 설치해 주세요."

    steps = parse_key_sequence(macro.payload)
    if not steps:
        return False, "반복할 키가 비어 있습니다. 예: BackSpace"

    if not runner_script.is_file():
        return False, f"매크로 실행 스크립트를 찾을 수 없습니다: {runner_script}"

    py = shutil.which("python3") or sys.executable or "/usr/bin/python3"
    ok = launch_detached([py, str(runner_script.resolve()), "--repeat-worker", macro.macro_id])
    if not ok:
        return False, f"반복 매크로 시작 실패: {macro.name}"
    _notify("매크로 반복 시작", f"{macro.name} (같은 단축키를 다시 누르면 정지)")
    return True, f"반복 매크로 시작: {macro.name} (같은 단축키를 다시 누르면 정지)"


def run_repeat_worker(
    macro: MacroEntry,
    pid_dir: Path = REPEAT_PID_DIR,
    max_seconds: float = 120.0,
) -> int:
    """Background worker loop sending key sequence repeatedly until SIGTERM or timeout."""
    if not shutil.which("xdotool"):
        return 1
    steps = parse_key_sequence(macro.payload)
    if not steps:
        return 1

    pid_dir.mkdir(parents=True, exist_ok=True)
    pid_file = get_repeat_pid_file(macro.macro_id, pid_dir=pid_dir)
    pid_file.write_text(str(os.getpid()), encoding="utf-8")

    stop_requested = {"flag": False}

    def _handle_stop(_signum: int, _frame: object) -> None:
        stop_requested["flag"] = True

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    interval_sec = max(0.03, min(5.0, macro.delay_ms / 1000.0))

    def _sleep_interruptible(duration: float) -> None:
        end_t = time.monotonic() + duration
        while not stop_requested["flag"]:
            rem = end_t - time.monotonic()
            if rem <= 0:
                break
            time.sleep(min(0.02, rem))

    try:
        # Short grace period so user can release the toggle hotkey cleanly.
        _sleep_interruptible(0.18)
        deadline = time.monotonic() + max_seconds
        while not stop_requested["flag"] and time.monotonic() < deadline:
            for kind, value in steps:
                if stop_requested["flag"]:
                    break
                if kind == "delay":
                    _sleep_interruptible(min(10.0, int(value) / 1000.0))
                else:
                    run_sync(["xdotool", "key", "--clearmodifiers", value], timeout=3)
            if stop_requested["flag"]:
                break
            _sleep_interruptible(interval_sec)
        return 0
    finally:
        try:
            if pid_file.is_file() and pid_file.read_text(encoding="utf-8").strip() == str(os.getpid()):
                pid_file.unlink(missing_ok=True)
        except OSError:
            pass


def create_backspace_toggle_preset() -> MacroEntry:
    """Create a ready-to-use BackSpace auto-repeat toggle macro preset."""
    return MacroEntry(
        macro_id=new_macro_id(),
        name="백스페이스 자동 반복 삭제 (토글)",
        shortcut="<Super>BackSpace",
        action_type="repeat",
        payload="BackSpace",
        delay_ms=60,
        enabled=True,
    )


def execute_macro(macro: MacroEntry) -> tuple[bool, str]:
    """Execute a single macro entry immediately."""
    if not macro.payload.strip():
        return False, "매크로 실행 내용(Payload)이 비어 있습니다."

    if macro.action_type == "repeat":
        return toggle_repeat_macro(macro)

    delay_sec = max(0, macro.delay_ms) / 1000.0
    if delay_sec > 0:
        time.sleep(delay_sec)

    if macro.action_type == "command":
        ok = launch_detached(["bash", "-lc", macro.payload])
        return (True, f"명령 실행 완료: {macro.name}") if ok else (False, "명령 실행 실패")

    if not shutil.which("xdotool"):
        return False, "xdotool이 설치되어 있지 않습니다. 먼저 매크로 도구를 설치해 주세요."

    if macro.action_type == "text":
        # Prefer clipboard paste via xclip so Korean/UTF-8 and multi-line text work reliably.
        if shutil.which("xclip"):
            previous = _get_clipboard_text()
            if not _set_clipboard_text(macro.payload):
                return False, "클립보드(xclip)에 텍스트를 복사하지 못했습니다."
            time.sleep(0.05)
            res = run_sync(["xdotool", "key", "--clearmodifiers", "ctrl+v"], timeout=5)
            time.sleep(0.12)
            if previous is not None:
                _set_clipboard_text(previous)
            if not res.ok:
                return False, f"붙여넣기 키 전송 실패: {res.stderr.strip()}"
            return True, f"텍스트 매크로 실행 완료: {macro.name}"

        res = run_sync(
            ["xdotool", "type", "--clearmodifiers", "--delay", "12", macro.payload],
            timeout=15,
        )
        if not res.ok:
            return False, f"xdotool type 실패: {res.stderr.strip()}"
        return True, f"텍스트 매크로 실행 완료: {macro.name}"

    if macro.action_type == "keys":
        steps = parse_key_sequence(macro.payload)
        if not steps:
            return False, "유효한 키 시퀀스가 없습니다."
        for kind, value in steps:
            if kind == "delay":
                time.sleep(min(10.0, int(value) / 1000.0))
            else:
                res = run_sync(["xdotool", "key", "--clearmodifiers", value], timeout=5)
                if not res.ok:
                    return False, f"키 전송 실패 ({value}): {res.stderr.strip()}"
                time.sleep(0.04)
        return True, f"키 시퀀스 매크로 실행 완료: {macro.name}"

    return False, f"지원하지 않는 매크로 유형: {macro.action_type}"


def find_macro_by_id(macro_id: str, config_file: Path = MACROS_FILE) -> Optional[MacroEntry]:
    for m in load_macros(config_file=config_file):
        if m.macro_id == macro_id:
            return m
    return None
