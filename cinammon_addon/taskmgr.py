#!/usr/bin/env python3
"""Linux Task Manager tools (gnome-system-monitor, htop/btop, Mission Center) & Ctrl+Shift+Esc shortcut."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from typing import Optional

from . import keybindings
from .runner import build_privileged_cmd, find_terminal_command, launch_detached, run_sync

TASKMGR_BINDING_ID = "cinammon-addon-taskmgr"
DEFAULT_TASKMGR_ACCEL = "<Primary><Shift>Escape"
MISSION_CENTER_FLATPAK_ID = "io.missioncenter.MissionCenter"


@dataclass
class TaskMgrStatus:
    gnome_monitor_installed: bool
    htop_installed: bool
    btop_installed: bool
    flatpak_available: bool
    mission_center_installed: bool
    shortcut_enabled: bool
    shortcut_binding: str
    shortcut_command: str


def _is_mission_center_installed() -> bool:
    if not shutil.which("flatpak"):
        return False
    res = run_sync(["flatpak", "info", MISSION_CENTER_FLATPAK_ID], timeout=10)
    return res.ok


def target_command_for(target_key: str) -> str:
    if target_key == "mission_center":
        return f"flatpak run {MISSION_CENTER_FLATPAK_ID}"
    if target_key == "btop":
        term = find_terminal_command("btop")
        if term:
            return " ".join(term)
        return "x-terminal-emulator -e btop"
    if target_key == "htop":
        term = find_terminal_command("htop")
        if term:
            return " ".join(term)
        return "x-terminal-emulator -e htop"
    return "gnome-system-monitor"


def target_key_from_command(command: str) -> str:
    if MISSION_CENTER_FLATPAK_ID in command:
        return "mission_center"
    if "btop" in command:
        return "btop"
    if "htop" in command:
        return "htop"
    return "gnome_system_monitor"


def get_status() -> TaskMgrStatus:
    existing = keybindings.get_custom_binding(TASKMGR_BINDING_ID)
    shortcut_enabled = existing is not None and bool(existing.bindings)
    shortcut_binding = existing.bindings[0] if (existing and existing.bindings) else DEFAULT_TASKMGR_ACCEL
    shortcut_command = existing.command if existing else "gnome-system-monitor"

    return TaskMgrStatus(
        gnome_monitor_installed=shutil.which("gnome-system-monitor") is not None,
        htop_installed=shutil.which("htop") is not None,
        btop_installed=shutil.which("btop") is not None,
        flatpak_available=shutil.which("flatpak") is not None,
        mission_center_installed=_is_mission_center_installed(),
        shortcut_enabled=shortcut_enabled,
        shortcut_binding=shortcut_binding,
        shortcut_command=shortcut_command,
    )


def enable_taskmgr_shortcut(
    target_key: str = "gnome_system_monitor",
    accel: str = DEFAULT_TASKMGR_ACCEL,
) -> tuple[bool, str]:
    cmd = target_command_for(target_key)
    return keybindings.upsert_custom_binding(
        binding_id=TASKMGR_BINDING_ID,
        name="작업관리자 실행 (Cinammon Addon)",
        command=cmd,
        bindings=[accel or DEFAULT_TASKMGR_ACCEL],
    )


def disable_taskmgr_shortcut() -> tuple[bool, str]:
    return keybindings.remove_custom_binding(TASKMGR_BINDING_ID)


def launch_task_manager(target_key: str) -> tuple[bool, str]:
    if target_key == "gnome_system_monitor":
        if not shutil.which("gnome-system-monitor"):
            return False, "gnome-system-monitor가 설치되어 있지 않습니다."
        ok = launch_detached(["gnome-system-monitor"])
        return (True, "시스템 감시를 실행했습니다.") if ok else (False, "시스템 감시 실행 실패")

    if target_key == "mission_center":
        if not _is_mission_center_installed():
            return False, "Mission Center(Flatpak)가 설치되어 있지 않습니다."
        ok = launch_detached(["flatpak", "run", MISSION_CENTER_FLATPAK_ID])
        return (True, "Mission Center를 실행했습니다.") if ok else (False, "Mission Center 실행 실패")

    if target_key in ("htop", "btop"):
        if not shutil.which(target_key):
            return False, f"{target_key}가 설치되어 있지 않습니다."
        term_cmd = find_terminal_command(target_key)
        if not term_cmd:
            return False, "실행할 터미널을 찾지 못했습니다."
        ok = launch_detached(term_cmd)
        return (True, f"터미널에서 {target_key}를 실행했습니다.") if ok else (False, f"{target_key} 실행 실패")

    return False, f"알 수 없는 작업관리자 대상: {target_key}"


def build_install_terminal_tools_cmd() -> list[str]:
    return build_privileged_cmd("install-taskmgr-tools")


def build_install_mission_center_cmd() -> list[str]:
    return [
        "flatpak",
        "install",
        "-y",
        "--noninteractive",
        "flathub",
        MISSION_CENTER_FLATPAK_ID,
    ]


def build_remove_mission_center_cmd() -> list[str]:
    return [
        "flatpak",
        "uninstall",
        "-y",
        "--noninteractive",
        MISSION_CENTER_FLATPAK_ID,
    ]
