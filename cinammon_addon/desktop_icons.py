#!/usr/bin/env python3
"""Desktop shortcut (.desktop) discovery, creation, Nemo trust marking, and management."""

from __future__ import annotations

import os
import re
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import antigravity, gdrive
from .runner import launch_detached, run_sync

APPLICATION_DIRS: tuple[Path, ...] = (
    Path.home() / ".local" / "share" / "applications",
    Path.home() / ".local" / "share" / "flatpak" / "exports" / "share" / "applications",
    Path("/var/lib/flatpak/exports/share/applications"),
    Path("/usr/share/applications"),
)


@dataclass
class DesktopShortcutInfo:
    path: Path
    name: str
    exec_cmd: str
    icon: str
    comment: str = ""
    terminal: bool = False


@dataclass
class InstalledAppInfo:
    desktop_path: Path
    name: str
    exec_cmd: str
    icon: str
    comment: str


def get_desktop_dir() -> Path:
    """Resolve the user's localized Desktop directory (e.g. ~/바탕화면 or ~/Desktop)."""
    if shutil.which("xdg-user-dir"):
        res = run_sync(["xdg-user-dir", "DESKTOP"])
        if res.ok and res.stdout.strip():
            candidate = Path(res.stdout.strip())
            if candidate != Path.home():
                return candidate

    user_dirs = Path.home() / ".config" / "user-dirs.dirs"
    if user_dirs.exists():
        for line in user_dirs.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r'^\s*XDG_DESKTOP_DIR\s*=\s*"([^"]+)"', line)
            if m:
                raw = m.group(1).replace("$HOME", str(Path.home()))
                return Path(os.path.expandvars(raw))

    for fallback in (Path.home() / "바탕화면", Path.home() / "Desktop"):
        if fallback.exists():
            return fallback
    return Path.home() / "Desktop"


def sanitize_filename(name: str) -> str:
    """Turn an arbitrary shortcut name into a safe .desktop file stem."""
    cleaned = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", name.strip())
    cleaned = re.sub(r"\s+", "_", cleaned).strip("._")
    return cleaned or "shortcut"


def parse_desktop_file(path: Path) -> Optional[DesktopShortcutInfo]:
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
    if no_display and path.parent != get_desktop_dir():
        return None

    return DesktopShortcutInfo(
        path=path,
        name=display_name,
        exec_cmd=exec_cmd,
        icon=icon,
        comment=comment,
        terminal=terminal,
    )


def render_desktop_shortcut(
    name: str,
    exec_cmd: str,
    icon: str = "application-x-executable",
    comment: str = "",
    terminal: bool = False,
) -> str:
    lines = [
        "[Desktop Entry]",
        "Version=1.0",
        "Type=Application",
        f"Name={name.strip()}",
    ]
    if comment.strip():
        lines.append(f"Comment={comment.strip()}")
    lines.extend(
        [
            f"Exec={exec_cmd.strip()}",
            f"Icon={icon.strip() or 'application-x-executable'}",
            f"Terminal={'true' if terminal else 'false'}",
            "StartupNotify=true",
        ]
    )
    return "\n".join(lines) + "\n"


def mark_trusted(desktop_file: Path) -> None:
    """Make a .desktop file executable and mark it trusted for Nemo desktop."""
    desktop_file.chmod(0o755)
    if shutil.which("gio"):
        run_sync(["gio", "set", str(desktop_file), "metadata::trusted", "true"], timeout=5)


def build_exec_for_kind(
    kind: str,
    target: str,
    web_app_mode: bool = True,
) -> tuple[str, str]:
    """Build (exec_command, default_icon) for 'command', 'url', or 'folder'."""
    clean = target.strip()
    if kind == "folder":
        folder_path = str(Path(clean).expanduser())
        opener = "nemo" if shutil.which("nemo") else "xdg-open"
        return f"{opener} {shlex.quote(folder_path)}", "folder"

    if kind == "url":
        url = clean
        if url and "://" not in url:
            url = f"https://{url}"
        if web_app_mode:
            for browser in ("google-chrome-stable", "google-chrome", "naver-whale-stable", "chromium"):
                if shutil.which(browser):
                    return f"{browser} --app={shlex.quote(url)}", "web-browser"
        return f"xdg-open {shlex.quote(url)}", "web-browser"

    # kind == "command"
    return clean, "application-x-executable"


def create_desktop_shortcut(
    name: str,
    kind: str,
    target: str,
    icon: str = "",
    comment: str = "",
    terminal: bool = False,
    web_app_mode: bool = True,
    desktop_dir: Optional[Path] = None,
) -> tuple[bool, str, Optional[Path]]:
    """Create a trusted .desktop launcher on the user's Desktop."""
    clean_name = name.strip()
    clean_target = target.strip()
    if not clean_name:
        return False, "아이콘 이름을 입력해 주세요.", None
    if not clean_target:
        return False, "실행 명령, URL 또는 폴더 경로를 입력해 주세요.", None

    exec_cmd, default_icon = build_exec_for_kind(kind, clean_target, web_app_mode=web_app_mode)
    final_icon = icon.strip() or default_icon

    dest_dir = desktop_dir or get_desktop_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    stem = sanitize_filename(clean_name)
    out_path = dest_dir / f"{stem}.desktop"

    content = render_desktop_shortcut(
        name=clean_name,
        exec_cmd=exec_cmd,
        icon=final_icon,
        comment=comment,
        terminal=terminal if kind == "command" else False,
    )
    out_path.write_text(content, encoding="utf-8")
    mark_trusted(out_path)
    return True, f"바탕화면 아이콘 생성 완료: {out_path}", out_path


def copy_app_to_desktop(
    source_desktop: Path,
    desktop_dir: Optional[Path] = None,
) -> tuple[bool, str, Optional[Path]]:
    """Copy an installed application's .desktop file to Desktop and mark it trusted."""
    if not source_desktop.is_file():
        return False, f"원본 앱 파일을 찾을 수 없습니다: {source_desktop}", None

    dest_dir = desktop_dir or get_desktop_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / source_desktop.name
    shutil.copy2(source_desktop, out_path)
    mark_trusted(out_path)
    return True, f"바탕화면에 앱 아이콘 생성 완료: {out_path}", out_path


def list_desktop_shortcuts(desktop_dir: Optional[Path] = None) -> list[DesktopShortcutInfo]:
    dest_dir = desktop_dir or get_desktop_dir()
    if not dest_dir.exists():
        return []
    results: list[DesktopShortcutInfo] = []
    for path in sorted(dest_dir.glob("*.desktop")):
        parsed = parse_desktop_file(path)
        if parsed is not None:
            results.append(parsed)
    return results


def list_installed_apps(app_dirs: tuple[Path, ...] = APPLICATION_DIRS) -> list[InstalledAppInfo]:
    """Scan standard application directories for installable .desktop launchers."""
    seen_names: set[str] = set()
    apps: list[InstalledAppInfo] = []
    for directory in app_dirs:
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.desktop")):
            if path.name in seen_names:
                continue
            parsed = parse_desktop_file(path)
            if parsed is None or not parsed.exec_cmd:
                continue
            seen_names.add(path.name)
            apps.append(
                InstalledAppInfo(
                    desktop_path=path,
                    name=parsed.name,
                    exec_cmd=parsed.exec_cmd,
                    icon=parsed.icon,
                    comment=parsed.comment,
                )
            )
    apps.sort(key=lambda a: a.name.lower())
    return apps


def create_quick_preset(preset_key: str, desktop_dir: Optional[Path] = None) -> tuple[bool, str, Optional[Path]]:
    """Create a one-click desktop shortcut for commonly used tools."""
    if preset_key == "addon":
        return create_desktop_shortcut(
            name="한국어 유틸리티 애드온",
            kind="command",
            target="cinnamon-settings cinammon_addon",
            icon="preferences-system",
            comment="Cinnamon 한국어 유틸리티 환경설정",
            desktop_dir=desktop_dir,
        )
    if preset_key == "chrome":
        src = Path("/usr/share/applications/google-chrome.desktop")
        if src.exists():
            return copy_app_to_desktop(src, desktop_dir=desktop_dir)
        return False, "Google Chrome이 설치되어 있지 않습니다.", None
    if preset_key == "whale":
        src = Path("/usr/share/applications/naver-whale.desktop")
        if src.exists():
            return copy_app_to_desktop(src, desktop_dir=desktop_dir)
        return False, "Naver Whale이 설치되어 있지 않습니다.", None
    if preset_key == "antigravity":
        st = antigravity.get_status()
        if st.desktop_file and st.desktop_file.exists():
            return copy_app_to_desktop(st.desktop_file, desktop_dir=desktop_dir)
        if st.exec_path and st.exec_path.exists():
            return create_desktop_shortcut(
                name="Antigravity IDE",
                kind="command",
                target=shlex.quote(str(st.exec_path)),
                icon=st.icon_path or "applications-development",
                comment="Google Antigravity Agentic IDE",
                desktop_dir=desktop_dir,
            )
        return False, "Antigravity IDE 설치 경로를 찾지 못했습니다.", None
    if preset_key == "gdrive":
        st = gdrive.get_status()
        mount_dir = st.configured_mount_dir
        return create_desktop_shortcut(
            name="Google Drive",
            kind="folder",
            target=str(mount_dir),
            icon="folder-remote",
            comment="마운트된 Google Drive 폴더 열기",
            desktop_dir=desktop_dir,
        )
    if preset_key == "taskmgr":
        return create_desktop_shortcut(
            name="시스템 감시 (작업관리자)",
            kind="command",
            target="gnome-system-monitor",
            icon="utilities-system-monitor",
            comment="프로세스 및 시스템 자원 모니터링",
            desktop_dir=desktop_dir,
        )
    return False, f"알 수 없는 빠른 아이콘 프리셋입니다: {preset_key}", None


def remove_desktop_shortcut(path: Path) -> tuple[bool, str]:
    try:
        if path.exists():
            path.unlink()
            return True, f"바탕화면 아이콘을 삭제했습니다: {path.name}"
        return True, "이미 삭제된 아이콘입니다."
    except OSError as exc:
        return False, f"삭제 실패: {exc}"


def launch_desktop_shortcut(shortcut: DesktopShortcutInfo) -> tuple[bool, str]:
    if not shortcut.exec_cmd:
        return False, "실행 명령이 비어 있습니다."
    # Strip FreeDesktop field codes like %U, %F, %u, %f
    cleaned = re.sub(r"\s+%[fFuUdDnNickvm]", "", shortcut.exec_cmd).strip()
    try:
        argv = shlex.split(cleaned)
    except ValueError:
        argv = ["bash", "-lc", cleaned]
    if shortcut.terminal:
        argv = ["x-terminal-emulator", "-e", *argv]
    ok = launch_detached(argv)
    return (True, f"아이콘을 실행했습니다: {shortcut.name}") if ok else (False, "실행에 실패했습니다.")


def open_desktop_folder(desktop_dir: Optional[Path] = None) -> bool:
    target = desktop_dir or get_desktop_dir()
    target.mkdir(parents=True, exist_ok=True)
    opener = shutil.which("nemo") or shutil.which("xdg-open")
    if not opener:
        return False
    return launch_detached([opener, str(target)])
