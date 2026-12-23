#!/usr/bin/env python3
"""Antigravity IDE detection (read-only), used by the desktop icon preset."""

from __future__ import annotations

import os
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .browsers import parse_apt_policy
from .runner import run_sync

DEFAULT_INSTALL_DIR = Path.home() / ".local" / "opt" / "antigravity-ide"
APPLICATIONS_DIR = Path.home() / ".local" / "share" / "applications"
SYSTEM_APPLICATIONS_DIR = Path("/usr/share/applications")
DESKTOP_FILE_NAME = "antigravity-ide.desktop"
APT_PACKAGE_NAME = "antigravity"
APT_REPO_LIST = Path("/etc/apt/sources.list.d/antigravity.list")
APT_REPO_SOURCES = Path("/etc/apt/sources.list.d/antigravity.sources")


@dataclass
class AntigravityStatus:
    installed: bool
    install_type: str  # "apt", "deb", "local", "none"
    exec_path: Optional[Path]
    desktop_file: Optional[Path]
    icon_path: Optional[str]
    apt_installed: bool = False
    apt_version: Optional[str] = None
    apt_candidate: Optional[str] = None
    apt_repo_configured: bool = False

    @property
    def apt_update_available(self) -> bool:
        return bool(
            self.apt_installed
            and self.apt_version
            and self.apt_candidate
            and self.apt_candidate != "(none)"
            and self.apt_candidate != self.apt_version
        )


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


def get_apt_status() -> tuple[bool, Optional[str], Optional[str], bool]:
    """Return (apt_installed, installed_version, candidate_version, repo_configured)."""
    repo_configured = APT_REPO_LIST.exists() or APT_REPO_SOURCES.exists()
    dpkg_res = run_sync(["dpkg-query", "-W", "-f=${Status}\t${Version}\n", APT_PACKAGE_NAME])
    apt_installed = False
    installed_ver: Optional[str] = None

    if dpkg_res.ok and "\t" in dpkg_res.stdout:
        status_str, ver_str = dpkg_res.stdout.strip().split("\t", 1)
        if "install ok installed" in status_str:
            apt_installed = True
            installed_ver = ver_str.strip()

    policy_res = run_sync(["apt-cache", "policy", APT_PACKAGE_NAME])
    _, candidate_ver = parse_apt_policy(policy_res.stdout) if policy_res.ok else (None, None)

    return apt_installed, installed_ver, candidate_ver, repo_configured


def _find_system_desktop_file() -> Optional[Path]:
    for name in ("antigravity.desktop", "antigravity-ide.desktop"):
        candidate = SYSTEM_APPLICATIONS_DIR / name
        if candidate.exists():
            return candidate
    return None


def get_status(
    install_dir: Path = DEFAULT_INSTALL_DIR,
    applications_dir: Path = APPLICATIONS_DIR,
) -> AntigravityStatus:
    apt_installed, apt_ver, apt_cand, apt_repo = get_apt_status()
    desktop_file = applications_dir / DESKTOP_FILE_NAME
    sys_desktop = _find_system_desktop_file()
    effective_desktop = desktop_file if desktop_file.exists() else sys_desktop
    parsed_exec, parsed_icon = _parse_desktop_file(desktop_file)

    if apt_installed:
        deb_bin = _find_deb_binary()
        return AntigravityStatus(
            installed=True,
            install_type="apt",
            exec_path=deb_bin or parsed_exec,
            desktop_file=effective_desktop,
            icon_path=parsed_icon or "antigravity",
            apt_installed=True,
            apt_version=apt_ver,
            apt_candidate=apt_cand,
            apt_repo_configured=apt_repo,
        )

    if parsed_exec and parsed_exec.exists():
        install_type = "deb" if str(parsed_exec).startswith("/usr/") else "local"
        return AntigravityStatus(
            installed=True,
            install_type=install_type,
            exec_path=parsed_exec,
            desktop_file=desktop_file if desktop_file.exists() else None,
            icon_path=parsed_icon,
            apt_installed=False,
            apt_version=apt_ver,
            apt_candidate=apt_cand,
            apt_repo_configured=apt_repo,
        )

    deb_bin = _find_deb_binary()
    if deb_bin:
        return AntigravityStatus(
            installed=True,
            install_type="deb",
            exec_path=deb_bin,
            desktop_file=effective_desktop,
            icon_path="antigravity-ide",
            apt_installed=False,
            apt_version=apt_ver,
            apt_candidate=apt_cand,
            apt_repo_configured=apt_repo,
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
                apt_installed=False,
                apt_version=apt_ver,
                apt_candidate=apt_cand,
                apt_repo_configured=apt_repo,
            )

    return AntigravityStatus(
        installed=False,
        install_type="none",
        exec_path=None,
        desktop_file=effective_desktop,
        icon_path=None,
        apt_installed=False,
        apt_version=apt_ver,
        apt_candidate=apt_cand,
        apt_repo_configured=apt_repo,
    )
