#!/usr/bin/env python3
"""Safe program uninstaller backend supporting APT (.deb), Flatpak, and local user apps."""

from __future__ import annotations

import re
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import desktop_icons
from .runner import build_privileged_cmd, run_sync

PROTECTED_APT_PREFIXES: tuple[str, ...] = (
    "cinnamon",
    "nemo",
    "muffin",
    "mint",
    "ubuntu",
    "linux-",
    "systemd",
    "xorg",
    "xserver",
    "lightdm",
    "apt",
    "dpkg",
    "dbus",
    "polkit",
    "policykit",
    "python3",
    "network-manager",
    "gnome-keyring",
    "gnome-terminal",
    "pulseaudio",
    "pipewire",
    "xapp",
    "xdg-",
)

PROTECTED_APT_EXACT: frozenset[str] = frozenset(
    {"bash", "sudo", "coreutils", "libc6", "seahorse", "gnome-system-monitor"}
)

LOCAL_APPS_DIR = Path.home() / ".local" / "share" / "applications"
LOCAL_OPT_DIR = Path.home() / ".local" / "opt"


@dataclass
class InstalledProgram:
    source: str  # "apt", "flatpak", "local"
    name: str
    identifier: str  # APT pkg name, Flatpak App ID, or local .desktop path
    version: str
    desktop_path: Optional[Path] = None
    local_exec_path: Optional[Path] = None


def is_protected_apt_package(pkg_name: str) -> bool:
    clean = pkg_name.strip().lower()
    if clean in PROTECTED_APT_EXACT:
        return True
    return any(clean.startswith(prefix) for prefix in PROTECTED_APT_PREFIXES)


def is_valid_apt_package_name(pkg_name: str) -> bool:
    return bool(re.match(r"^[a-z0-9][a-z0-9+.-]+$", pkg_name.strip()))


def list_apt_gui_programs(apps_dir: Path = Path("/usr/share/applications")) -> list[InstalledProgram]:
    """Discover removable APT GUI applications by mapping /usr/share/applications/*.desktop via dpkg -S."""
    if not apps_dir.is_dir():
        return []

    desktop_files = sorted(apps_dir.glob("*.desktop"))
    if not desktop_files:
        return []

    parsed_by_path: dict[str, desktop_icons.DesktopShortcutInfo] = {}
    for df in desktop_files:
        info = desktop_icons.parse_desktop_file(df)
        if info is not None and info.exec_cmd:
            parsed_by_path[str(df)] = info

    if not parsed_by_path:
        return []

    res = run_sync(["dpkg", "-S", *parsed_by_path.keys()], timeout=15)
    # dpkg -S returns non-zero if even one file is unowned, while still printing owned files to stdout.
    pkg_to_info: dict[str, tuple[desktop_icons.DesktopShortcutInfo, Path]] = {}
    for line in res.stdout.splitlines():
        if ": " not in line:
            continue
        raw_pkgs, fpath = line.split(": ", 1)
        pkg = raw_pkgs.split(",", 1)[0].split(":", 1)[0].strip()
        if not pkg or is_protected_apt_package(pkg):
            continue
        info = parsed_by_path.get(fpath.strip())
        if info is None:
            continue
        if pkg not in pkg_to_info:
            pkg_to_info[pkg] = (info, Path(fpath.strip()))

    if not pkg_to_info:
        return []

    versions: dict[str, str] = {}
    q_res = run_sync(
        ["dpkg-query", "-W", "-f=${Package}\t${Version}\n", *pkg_to_info.keys()],
        timeout=15,
    )
    for line in q_res.stdout.splitlines():
        if "\t" in line:
            p, v = line.split("\t", 1)
            versions[p.strip()] = v.strip()

    programs: list[InstalledProgram] = []
    for pkg, (info, dpath) in pkg_to_info.items():
        programs.append(
            InstalledProgram(
                source="apt",
                name=info.name,
                identifier=pkg,
                version=versions.get(pkg, "-"),
                desktop_path=dpath,
            )
        )
    programs.sort(key=lambda item: item.name.lower())
    return programs


def parse_flatpak_list(output: str) -> list[InstalledProgram]:
    programs: list[InstalledProgram] = []
    for line in output.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        app_id = parts[0].strip()
        name = parts[1].strip() or app_id
        version = parts[2].strip() if len(parts) >= 3 and parts[2].strip() else "-"
        programs.append(
            InstalledProgram(
                source="flatpak",
                name=name,
                identifier=app_id,
                version=version,
            )
        )
    programs.sort(key=lambda item: item.name.lower())
    return programs


def list_flatpak_programs() -> list[InstalledProgram]:
    if not shutil.which("flatpak"):
        return []
    res = run_sync(["flatpak", "list", "--app", "--columns=application,name,version"], timeout=15)
    if not res.ok:
        return []
    return parse_flatpak_list(res.stdout)


def list_local_programs(local_apps_dir: Path = LOCAL_APPS_DIR) -> list[InstalledProgram]:
    if not local_apps_dir.is_dir():
        return []
    programs: list[InstalledProgram] = []
    for path in sorted(local_apps_dir.glob("*.desktop")):
        info = desktop_icons.parse_desktop_file(path)
        if info is None:
            continue
        exec_path: Optional[Path] = None
        if info.exec_cmd:
            try:
                tok = shlex.split(info.exec_cmd)[0]
                cand = Path(tok).expanduser()
                if cand.exists():
                    exec_path = cand
            except (ValueError, IndexError):
                pass
        programs.append(
            InstalledProgram(
                source="local",
                name=info.name,
                identifier=path.name,
                version="로컬 앱",
                desktop_path=path,
                local_exec_path=exec_path,
            )
        )
    programs.sort(key=lambda item: item.name.lower())
    return programs


def list_all_programs() -> list[InstalledProgram]:
    items = (
        list_flatpak_programs()
        + list_local_programs()
        + list_apt_gui_programs()
    )
    items.sort(key=lambda p: ({"flatpak": 0, "local": 1, "apt": 2}.get(p.source, 9), p.name.lower()))
    return items


def build_remove_apt_cmd(pkg_name: str, purge: bool = False) -> list[str]:
    clean = pkg_name.strip()
    if not is_valid_apt_package_name(clean):
        raise ValueError(f"올바르지 않은 패키지 이름입니다: {pkg_name}")
    if is_protected_apt_package(clean):
        raise ValueError(f"핵심 시스템 패키지는 삭제할 수 없습니다: {pkg_name}")
    action = "purge-apt-package" if purge else "remove-apt-package"
    return build_privileged_cmd(action, clean)


def build_autoremove_apt_cmd() -> list[str]:
    return build_privileged_cmd("autoremove-apt")


def build_remove_flatpak_cmd(app_id: str) -> list[str]:
    return ["flatpak", "uninstall", "-y", "--noninteractive", app_id.strip()]


def remove_local_program(
    program: InstalledProgram,
    local_opt_root: Path = LOCAL_OPT_DIR,
) -> tuple[bool, str]:
    """Remove a user-local .desktop launcher and, if installed under ~/.local/opt/<app>, its folder."""
    removed: list[str] = []
    if program.desktop_path and program.desktop_path.exists():
        program.desktop_path.unlink()
        removed.append(str(program.desktop_path))
        if shutil.which("update-desktop-database"):
            run_sync(["update-desktop-database", str(program.desktop_path.parent)])

    opt_resolved = local_opt_root.expanduser().resolve()
    if program.local_exec_path and program.local_exec_path.exists():
        exe_resolved = program.local_exec_path.resolve()
        if opt_resolved in exe_resolved.parents:
            # Find the immediate child directory inside ~/.local/opt/
            rel = exe_resolved.relative_to(opt_resolved)
            app_dir = opt_resolved / rel.parts[0]
            if app_dir.is_dir():
                shutil.rmtree(app_dir)
                removed.append(str(app_dir))
            elif app_dir.is_file():
                app_dir.unlink()
                removed.append(str(app_dir))

    if not removed:
        return True, "삭제할 로컬 파일이 없습니다."
    return True, "로컬 프로그램 삭제 완료:\n- " + "\n- ".join(removed)
