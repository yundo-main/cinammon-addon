#!/usr/bin/env python3
"""Google Drive single-method mounting via rclone, systemd --user, and Nemo sidebar bookmark."""

from __future__ import annotations

import re
import shlex
import shutil
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .runner import build_privileged_cmd, find_terminal_command, launch_detached, run_sync

SERVICE_NAME = "rclone-gdrive.service"
SYSTEMD_USER_DIR = Path.home() / ".config" / "systemd" / "user"
GTK_BOOKMARKS_FILE = Path.home() / ".config" / "gtk-3.0" / "bookmarks"
DEFAULT_MOUNT_DIR = Path.home() / "GoogleDrive"


@dataclass
class RcloneRemote:
    name: str
    remote_type: str


@dataclass
class GDriveStatus:
    rclone_installed: bool
    rclone_version: Optional[str]
    fuse3_installed: bool
    remotes: list[RcloneRemote]
    service_exists: bool
    service_active: bool
    service_enabled: bool
    configured_remote: Optional[str]
    configured_mount_dir: Path
    is_mounted: bool
    nemo_bookmark_present: bool


def _is_pkg_installed(pkg_name: str) -> bool:
    res = run_sync(["dpkg-query", "-W", "-f=${Status}", pkg_name])
    return res.ok and "install ok installed" in res.stdout


def get_rclone_version() -> Optional[str]:
    if not shutil.which("rclone"):
        return None
    res = run_sync(["rclone", "version"])
    if not res.ok:
        return None
    lines = res.stdout.splitlines()
    return lines[0].strip() if lines else None


def list_remotes() -> list[RcloneRemote]:
    """List configured rclone remotes with their backend types."""
    if not shutil.which("rclone"):
        return []
    res = run_sync(["rclone", "listremotes", "--long"])
    if not res.ok:
        return []
    remotes: list[RcloneRemote] = []
    for line in res.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        name = parts[0].rstrip(":")
        rtype = parts[1] if len(parts) > 1 else "unknown"
        remotes.append(RcloneRemote(name=name, remote_type=rtype))
    return remotes


def _bookmark_uri(path: Path) -> str:
    return "file://" + urllib.parse.quote(str(path.expanduser().resolve()))


def has_nemo_bookmark(
    mount_dir: Path = DEFAULT_MOUNT_DIR,
    bookmarks_file: Path = GTK_BOOKMARKS_FILE,
) -> bool:
    if not bookmarks_file.exists():
        return False
    uri = _bookmark_uri(mount_dir)
    for line in bookmarks_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip().startswith(uri):
            return True
    return False


def ensure_nemo_bookmark(
    mount_dir: Path = DEFAULT_MOUNT_DIR,
    label: str = "Google Drive",
    bookmarks_file: Path = GTK_BOOKMARKS_FILE,
) -> tuple[bool, str]:
    """Add mount_dir to GTK3/Nemo bookmarks so Google Drive appears in Nemo's left sidebar."""
    target = mount_dir.expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    uri = _bookmark_uri(target)

    bookmarks_file.parent.mkdir(parents=True, exist_ok=True)
    lines = (
        bookmarks_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        if bookmarks_file.exists()
        else []
    )
    if any(line.strip().startswith(uri) for line in lines):
        return True, f"Nemo 사이드바에 '{label}' 북마크가 이미 등록되어 있습니다."

    lines.append(f"{uri} {label}")
    bookmarks_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True, f"Nemo 사이드바에 '{label}'({target}) 북마크를 추가했습니다."


def parse_service_unit(unit_text: str) -> tuple[Optional[str], Optional[Path]]:
    """Extract remote name and mount directory from an existing systemd unit file."""
    remote: Optional[str] = None
    mount_dir: Optional[Path] = None
    for line in unit_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("ExecStart="):
            raw = stripped.split("=", 1)[1].strip()
            try:
                tokens = shlex.split(raw)
            except ValueError:
                tokens = raw.split()
            if "mount" in tokens:
                idx = tokens.index("mount")
                if idx + 2 < len(tokens):
                    remote = tokens[idx + 1].rstrip(":")
                    mount_dir = Path(tokens[idx + 2])
    return remote, mount_dir


def render_systemd_unit(
    remote_name: str,
    mount_dir: Path,
    vfs_cache_mode: str = "full",
    vfs_cache_max_age: str = "24h",
    dir_cache_time: str = "5m",
    rclone_bin: Optional[str] = None,
    fusermount_bin: Optional[str] = None,
) -> str:
    """Render a systemd --user service unit for mounting Google Drive via rclone."""
    clean_remote = remote_name.strip().rstrip(":")
    if not clean_remote or not re.match(r"^[A-Za-z0-9._-]+$", clean_remote):
        raise ValueError(f"올바르지 않은 rclone 원격 이름입니다: {remote_name}")

    rclone_exec = rclone_bin or shutil.which("rclone") or "/usr/bin/rclone"
    fuser_exec = fusermount_bin or shutil.which("fusermount3") or shutil.which("fusermount") or "/usr/bin/fusermount3"
    mount_str = str(mount_dir.expanduser().resolve())
    quoted_mount = shlex.quote(mount_str)

    return (
        "[Unit]\n"
        f"Description=Google Drive rclone mount ({clean_remote})\n"
        "After=network-online.target\n"
        "Wants=network-online.target\n\n"
        "[Service]\n"
        "Type=notify\n"
        f"ExecStartPre=/bin/mkdir -p {quoted_mount}\n"
        f"ExecStart={shlex.quote(rclone_exec)} mount {clean_remote}: {quoted_mount} "
        f"--vfs-cache-mode {vfs_cache_mode} "
        f"--vfs-cache-max-age {vfs_cache_max_age} "
        f"--dir-cache-time {dir_cache_time} "
        "--poll-interval 15s "
        "--vfs-read-chunk-size 32M "
        "--vfs-read-chunk-size-limit 256M "
        "--log-level INFO\n"
        f"ExecStop={shlex.quote(fuser_exec)} -uz {quoted_mount}\n"
        "Restart=on-failure\n"
        "RestartSec=10\n\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )


def _is_path_mounted(mount_dir: Path) -> bool:
    res = run_sync(["findmnt", "-n", str(mount_dir)])
    return res.ok and bool(res.stdout.strip())


def get_status(
    systemd_dir: Path = SYSTEMD_USER_DIR,
    bookmarks_file: Path = GTK_BOOKMARKS_FILE,
) -> GDriveStatus:
    service_path = systemd_dir / SERVICE_NAME
    service_exists = service_path.exists()
    configured_remote: Optional[str] = None
    configured_mount = DEFAULT_MOUNT_DIR

    if service_exists:
        remote, mdir = parse_service_unit(service_path.read_text(encoding="utf-8", errors="ignore"))
        configured_remote = remote
        if mdir:
            configured_mount = mdir

    active = run_sync(["systemctl", "--user", "is-active", SERVICE_NAME]).stdout.strip() == "active"
    enabled = run_sync(["systemctl", "--user", "is-enabled", SERVICE_NAME]).stdout.strip() == "enabled"

    return GDriveStatus(
        rclone_installed=shutil.which("rclone") is not None,
        rclone_version=get_rclone_version(),
        fuse3_installed=_is_pkg_installed("fuse3") or shutil.which("fusermount3") is not None,
        remotes=list_remotes(),
        service_exists=service_exists,
        service_active=active,
        service_enabled=enabled,
        configured_remote=configured_remote,
        configured_mount_dir=configured_mount,
        is_mounted=_is_path_mounted(configured_mount),
        nemo_bookmark_present=has_nemo_bookmark(configured_mount, bookmarks_file=bookmarks_file),
    )


def build_install_rclone_cmd() -> list[str]:
    return build_privileged_cmd("install-rclone")


def launch_rclone_config_terminal(remote_name: str = "gdrive") -> tuple[bool, str]:
    """Open an interactive terminal so the user can authenticate Google Drive with rclone."""
    if not shutil.which("rclone"):
        return False, "먼저 rclone을 설치해 주세요."

    clean = remote_name.strip().rstrip(":") or "gdrive"
    if not re.match(r"^[A-Za-z0-9._-]+$", clean):
        return False, f"원격 이름은 영문/숫자/._-만 사용할 수 있습니다: {remote_name}"

    shell_cmd = (
        f"echo '=== rclone Google Drive 원격({clean}) 인증 ==='; "
        "echo '1) 웹 브라우저가 열리면 Google 계정으로 로그인하고 권한을 허용해 주세요.'; "
        "echo '2) 인증 후 터미널에 Shared Drive 여부를 물으면 n 입력 후 Enter를 누르세요.'; "
        "echo ''; "
        f"rclone config create {shlex.quote(clean)} drive config_is_local=true; "
        "echo ''; echo '현재 등록된 rclone 원격 목록:'; rclone listremotes --long; "
        "echo ''; echo '창을 닫으려면 Enter를 누르세요.'; read -r"
    )
    term_cmd = find_terminal_command(shell_cmd)
    if not term_cmd:
        return False, "실행할 터미널 에뮬레이터를 찾지 못했습니다. 터미널에서 `rclone config`를 직접 실행해 주세요."

    if launch_detached(term_cmd):
        return True, f"터미널에서 Google Drive 원격({clean}) 인증을 시작했습니다."
    return False, "터미널 실행에 실패했습니다."


def setup_and_start_mount(
    remote_name: str,
    mount_dir: Path,
    enable_autostart: bool = True,
    vfs_cache_mode: str = "full",
    systemd_dir: Path = SYSTEMD_USER_DIR,
    bookmarks_file: Path = GTK_BOOKMARKS_FILE,
) -> tuple[bool, str]:
    """Write systemd --user service, add Nemo sidebar bookmark, reload daemon, and start mount."""
    clean_remote = remote_name.strip().rstrip(":")
    existing_remotes = {r.name for r in list_remotes()}
    if clean_remote not in existing_remotes:
        return (
            False,
            f"rclone 원격 '{clean_remote}'이(가) 아직 등록되지 않았습니다. "
            "먼저 'Google 원격 추가' 버튼을 눌러 Google 계정 인증을 완료해 주세요.",
        )

    mount_resolved = mount_dir.expanduser().resolve()
    mount_resolved.mkdir(parents=True, exist_ok=True)

    systemd_dir.mkdir(parents=True, exist_ok=True)
    unit_text = render_systemd_unit(
        remote_name=clean_remote,
        mount_dir=mount_resolved,
        vfs_cache_mode=vfs_cache_mode,
    )
    service_path = systemd_dir / SERVICE_NAME
    service_path.write_text(unit_text, encoding="utf-8")

    reload_res = run_sync(["systemctl", "--user", "daemon-reload"])
    if not reload_res.ok:
        return False, f"systemd daemon-reload 실패: {reload_res.stderr.strip()}"

    if enable_autostart:
        en_res = run_sync(["systemctl", "--user", "enable", SERVICE_NAME])
        if not en_res.ok:
            return False, f"자동 시작 활성화 실패: {en_res.stderr.strip()}"
    else:
        run_sync(["systemctl", "--user", "disable", SERVICE_NAME])

    start_res = run_sync(["systemctl", "--user", "restart", SERVICE_NAME], timeout=45)
    if not start_res.ok:
        return False, f"마운트 서비스 시작 실패: {start_res.stderr.strip()}"

    return True, f"Google Drive({clean_remote}:)가 {mount_resolved}에 마운트되어 탐색기에 표시됩니다."


def stop_mount(disable_autostart: bool = False) -> tuple[bool, str]:
    """Stop rclone Google Drive mount service and optionally disable autostart."""
    res = run_sync(["systemctl", "--user", "stop", SERVICE_NAME])
    if disable_autostart:
        run_sync(["systemctl", "--user", "disable", SERVICE_NAME])
    if not res.ok:
        return False, f"서비스 중지 실패: {res.stderr.strip()}"
    return True, "Google Drive 마운트 서비스를 중지했습니다."


def remove_service(systemd_dir: Path = SYSTEMD_USER_DIR) -> tuple[bool, str]:
    """Stop, disable, and remove the systemd user service file."""
    run_sync(["systemctl", "--user", "disable", "--now", SERVICE_NAME])
    service_path = systemd_dir / SERVICE_NAME
    if service_path.exists():
        service_path.unlink()
    run_sync(["systemctl", "--user", "daemon-reload"])
    return True, "Google Drive 자동 마운트 서비스를 제거했습니다."


def open_mount_folder(mount_dir: Path = DEFAULT_MOUNT_DIR) -> bool:
    target = mount_dir.expanduser()
    target.mkdir(parents=True, exist_ok=True)
    opener = shutil.which("nemo") or shutil.which("xdg-open")
    if not opener:
        return False
    return launch_detached([opener, str(target)])
