#!/usr/bin/env python3
"""Antigravity IDE local installer (.deb / archive / AppImage / folder) & .desktop manager."""

from __future__ import annotations

import os
import shlex
import shutil
import stat
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .runner import build_privileged_cmd, launch_detached, run_sync

DEFAULT_INSTALL_DIR = Path.home() / ".local" / "opt" / "antigravity-ide"
APPLICATIONS_DIR = Path.home() / ".local" / "share" / "applications"
DESKTOP_FILE_NAME = "antigravity-ide.desktop"


@dataclass
class AntigravityStatus:
    installed: bool
    install_type: str  # "deb", "local", "none"
    exec_path: Optional[Path]
    desktop_file: Optional[Path]
    icon_path: Optional[str]


def _find_deb_binary() -> Optional[Path]:
    for candidate in ("antigravity-ide", "antigravity"):
        found = shutil.which(candidate)
        if found:
            return Path(found)
    return None


def _parse_desktop_file(desktop_path: Path) -> tuple[Optional[Path], Optional[str]]:
    if not desktop_path.exists():
        return None, None
    exec_path: Optional[Path] = None
    icon: Optional[str] = None
    for line in desktop_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("Exec="):
            raw = line.split("=", 1)[1].strip()
            try:
                parts = shlex.split(raw)
                if parts:
                    exec_path = Path(parts[0])
            except ValueError:
                exec_path = Path(raw.split()[0])
        elif line.startswith("Icon="):
            icon = line.split("=", 1)[1].strip()
    return exec_path, icon


def _find_executable_in_dir(root: Path) -> Optional[Path]:
    preferred_names = ("antigravity-ide", "antigravity", "Antigravity")
    for name in preferred_names:
        direct = root / name
        if direct.is_file():
            return direct
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name in preferred_names:
            return path
    for path in sorted(root.glob("*.AppImage")):
        if path.is_file():
            return path
    # Fallback: executable regular file at top 2 levels
    for depth_glob in ("*", "*/*"):
        for path in sorted(root.glob(depth_glob)):
            if path.is_file() and os.access(path, os.X_OK) and not path.suffix in (".so", ".sh", ".pak"):
                return path
    return None


def _find_icon_in_dir(root: Path) -> Optional[str]:
    candidates = [
        root / "resources" / "app" / "resources" / "linux" / "code.png",
        root / "antigravity.png",
        root / "icon.png",
        root / "icon.svg",
    ]
    for c in candidates:
        if c.is_file():
            return str(c)
    for ext in ("*.svg", "*.png"):
        for path in sorted(root.rglob(ext)):
            lower = path.name.lower()
            if any(token in lower for token in ("antigravity", "icon", "logo", "app")):
                return str(path)
    return "applications-development"


def get_status(
    install_dir: Path = DEFAULT_INSTALL_DIR,
    applications_dir: Path = APPLICATIONS_DIR,
) -> AntigravityStatus:
    desktop_file = applications_dir / DESKTOP_FILE_NAME
    parsed_exec, parsed_icon = _parse_desktop_file(desktop_file)

    if parsed_exec and parsed_exec.exists():
        install_type = "deb" if str(parsed_exec).startswith("/usr/") else "local"
        return AntigravityStatus(
            installed=True,
            install_type=install_type,
            exec_path=parsed_exec,
            desktop_file=desktop_file if desktop_file.exists() else None,
            icon_path=parsed_icon,
        )

    deb_bin = _find_deb_binary()
    if deb_bin:
        return AntigravityStatus(
            installed=True,
            install_type="deb",
            exec_path=deb_bin,
            desktop_file=desktop_file if desktop_file.exists() else None,
            icon_path="antigravity-ide",
        )

    if install_dir.exists():
        found_bin = _find_executable_in_dir(install_dir)
        if found_bin:
            return AntigravityStatus(
                installed=True,
                install_type="local",
                exec_path=found_bin,
                desktop_file=desktop_file if desktop_file.exists() else None,
                icon_path=_find_icon_in_dir(install_dir),
            )

    return AntigravityStatus(
        installed=False,
        install_type="none",
        exec_path=None,
        desktop_file=desktop_file if desktop_file.exists() else None,
        icon_path=None,
    )


def render_desktop_entry(exec_path: Path, icon: Optional[str] = None) -> str:
    """Render a FreeDesktop .desktop entry for Antigravity IDE."""
    quoted_exec = shlex.quote(str(exec_path))
    icon_value = icon or "applications-development"
    return (
        "[Desktop Entry]\n"
        "Version=1.0\n"
        "Type=Application\n"
        "Name=Antigravity IDE\n"
        "Comment=Google Antigravity Agentic IDE\n"
        f"Exec={quoted_exec} %F\n"
        f"Icon={icon_value}\n"
        "Terminal=false\n"
        "Categories=Development;IDE;\n"
        "StartupNotify=true\n"
        "StartupWMClass=antigravity-ide\n"
    )


def register_desktop_entry(
    exec_path: Path,
    icon: Optional[str] = None,
    applications_dir: Path = APPLICATIONS_DIR,
) -> Path:
    """Write ~/.local/share/applications/antigravity-ide.desktop and refresh desktop database."""
    applications_dir.mkdir(parents=True, exist_ok=True)
    desktop_path = applications_dir / DESKTOP_FILE_NAME
    desktop_path.write_text(render_desktop_entry(exec_path, icon), encoding="utf-8")
    desktop_path.chmod(0o644)
    if shutil.which("update-desktop-database"):
        run_sync(["update-desktop-database", str(applications_dir)])
    return desktop_path


def _safe_extract_tar(archive: Path, dest: Path) -> None:
    dest_resolved = dest.resolve()
    with tarfile.open(archive, "r:*") as tf:
        for member in tf.getmembers():
            target = (dest / member.name).resolve()
            if not str(target).startswith(str(dest_resolved) + os.sep) and target != dest_resolved:
                raise ValueError(f"안전하지 않은 아카이브 경로가 포함되어 있습니다: {member.name}")
        try:
            tf.extractall(dest, filter="data")
        except TypeError:
            tf.extractall(dest)


def _safe_extract_zip(archive: Path, dest: Path) -> None:
    dest_resolved = dest.resolve()
    with zipfile.ZipFile(archive, "r") as zf:
        for info in zf.infolist():
            target = (dest / info.filename).resolve()
            if not str(target).startswith(str(dest_resolved) + os.sep) and target != dest_resolved:
                raise ValueError(f"안전하지 않은 ZIP 경로가 포함되어 있습니다: {info.filename}")
        zf.extractall(dest)


def _ensure_executable(path: Path) -> None:
    mode = path.stat().st_mode
    path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def is_deb_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() == ".deb"


def build_install_deb_cmd(deb_path: Path) -> list[str]:
    return build_privileged_cmd("install-local-deb", str(deb_path.resolve()))


def install_local_package(
    source_path: Path,
    install_dir: Path = DEFAULT_INSTALL_DIR,
    applications_dir: Path = APPLICATIONS_DIR,
    register_shortcut: bool = True,
) -> tuple[bool, str, Optional[Path]]:
    """Install Antigravity IDE from a local archive, AppImage, binary, or unpacked directory."""
    source = source_path.expanduser().resolve()
    if not source.exists():
        return False, f"선택한 경로가 존재하지 않습니다: {source}", None

    if is_deb_file(source):
        return False, ".deb 파일은 관리자 권한(pkexec) 설치 경로를 사용하세요.", None

    install_dir = install_dir.expanduser().resolve()
    if install_dir.exists():
        # Avoid deleting source if source is inside install_dir
        if source != install_dir and install_dir not in source.parents:
            shutil.rmtree(install_dir)
    install_dir.mkdir(parents=True, exist_ok=True)

    lower_name = source.name.lower()
    exec_path: Optional[Path] = None

    if source.is_dir():
        if source != install_dir:
            shutil.copytree(source, install_dir, dirs_exist_ok=True, symlinks=True)
        exec_path = _find_executable_in_dir(install_dir)
    elif lower_name.endswith((".tar.gz", ".tgz", ".tar.xz", ".txz", ".tar.bz2", ".tar")):
        _safe_extract_tar(source, install_dir)
        exec_path = _find_executable_in_dir(install_dir)
    elif lower_name.endswith(".zip"):
        _safe_extract_zip(source, install_dir)
        exec_path = _find_executable_in_dir(install_dir)
    else:
        # AppImage or standalone executable
        target_bin = install_dir / source.name
        shutil.copy2(source, target_bin)
        _ensure_executable(target_bin)
        exec_path = target_bin

    if not exec_path or not exec_path.exists():
        return False, f"설치 디렉터리({install_dir})에서 실행 파일을 찾지 못했습니다.", None

    _ensure_executable(exec_path)
    icon = _find_icon_in_dir(install_dir)

    msg = f"설치 완료: {exec_path}"
    if register_shortcut:
        desktop = register_desktop_entry(exec_path, icon=icon, applications_dir=applications_dir)
        msg += f"\n앱 메뉴 바로가기 등록: {desktop}"

    return True, msg, exec_path


def uninstall_local(
    install_dir: Path = DEFAULT_INSTALL_DIR,
    applications_dir: Path = APPLICATIONS_DIR,
) -> tuple[bool, str]:
    """Remove locally installed Antigravity IDE directory and .desktop entry."""
    removed: list[str] = []
    desktop_path = applications_dir / DESKTOP_FILE_NAME
    if desktop_path.exists():
        desktop_path.unlink()
        removed.append(str(desktop_path))
        if shutil.which("update-desktop-database"):
            run_sync(["update-desktop-database", str(applications_dir)])

    if install_dir.exists():
        shutil.rmtree(install_dir)
        removed.append(str(install_dir))

    if not removed:
        return True, "제거할 로컬 설치 파일이 없습니다."
    return True, "제거 완료:\n- " + "\n- ".join(removed)


def launch_antigravity(exec_path: Path) -> bool:
    return launch_detached([str(exec_path)])
