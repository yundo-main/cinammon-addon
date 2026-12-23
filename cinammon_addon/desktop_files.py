#!/usr/bin/env python3
"""Read-only parser for FreeDesktop .desktop files, used by the program uninstaller."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class DesktopFileInfo:
    path: Path
    name: str
    exec_cmd: str
    icon: str
    comment: str = ""
    terminal: bool = False


def parse_desktop_file(path: Path) -> Optional[DesktopFileInfo]:
    """Parse basic fields from a FreeDesktop .desktop file."""
    if not path.is_file():
        return None
    in_main = False
    name = ""
    name_ko = ""
    exec_cmd = ""
    icon = ""
    comment = ""
    terminal = False
    no_display = False

    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            in_main = stripped == "[Desktop Entry]"
            continue
        if not in_main or "=" not in stripped:
            continue
        key, val = stripped.split("=", 1)
        key = key.strip()
        val = val.strip()
        if key == "Name":
            name = val
        elif key == "Name[ko]":
            name_ko = val
        elif key == "Exec":
            exec_cmd = val
        elif key == "Icon":
            icon = val
        elif key == "Comment" and not comment:
            comment = val
        elif key == "Comment[ko]":
            comment = val
        elif key == "Terminal":
            terminal = val.lower() == "true"
        elif key == "NoDisplay":
            no_display = val.lower() == "true"

    display_name = name_ko or name or path.stem
    if no_display:
        return None

    return DesktopFileInfo(
        path=path,
        name=display_name,
        exec_cmd=exec_cmd,
        icon=icon,
        comment=comment,
        terminal=terminal,
    )
