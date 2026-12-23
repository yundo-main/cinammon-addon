#!/usr/bin/env python3
"""Chrome Remote Desktop backend: Mint-compatible install, :0 live-display patch, and service control."""

from __future__ import annotations

import getpass
import json
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .runner import PROJECT_ROOT, build_privileged_cmd, find_terminal_command, launch_detached, run_sync

CRD_SHARED_LIB = Path("/opt/google/chrome-remote-desktop/shared_lib.py")
CRD_SESSION_FILE = Path.home() / ".chrome-remote-desktop-session"
CRD_CONFIG_DIR = Path.home() / ".config" / "chrome-remote-desktop"
XWRAPPER_CONFIG = Path("/etc/X11/Xwrapper.config")
LIGHTDM_CONF_DIR = Path("/etc/lightdm/lightdm.conf.d")
LIGHTDM_MAIN_CONF = Path("/etc/lightdm/lightdm.conf")
LIGHTDM_AUTOLOGIN_CONF = LIGHTDM_CONF_DIR / "80-cinammon-addon-autologin.conf"
LOCK_ON_LOGIN_AUTOSTART_NAME = "cinammon-addon-lock-on-login.desktop"
MANUAL_DOC_PATH = PROJECT_ROOT / "docs" / "chrome-remote-desktop-manual.md"
DISPLAY0_PATCH_MARKER = "Attaching Chrome Remote Desktop directly to existing display :0."

CRD_ACCESS_URL = "https://remotedesktop.google.com/access"
CRD_HEADLESS_URL = "https://remotedesktop.google.com/headless"


@dataclass
class CrdStatus:
    username: str
    installed: bool
    version: Optional[str]
    held: bool
    service_active: bool
    service_enabled: bool
    host_registered: bool
    display0_patched: bool
    xwrapper_anybody: bool
    session_script_ready: bool
    active_host_display: Optional[str]
    lightdm_autologin_enabled: bool = False
    lock_on_login_enabled: bool = False
    host_owner: Optional[str] = None


def current_username() -> str:
    return getpass.getuser()


def _detect_package() -> tuple[bool, Optional[str], bool]:
    res = run_sync(["dpkg-query", "-W", "-f=${Status}\t${Version}\n", "chrome-remote-desktop"])
    if not res.ok or "\t" not in res.stdout:
        return False, None, False
    status_str, ver = res.stdout.strip().split("\t", 1)
    installed = "ok installed" in status_str
    held = status_str.startswith("hold ")
    return installed, (ver.strip() if installed else None), held


def is_display0_patched(shared_lib_path: Path = CRD_SHARED_LIB) -> bool:
    if not shared_lib_path.is_file():
        return False
    try:
        return DISPLAY0_PATCH_MARKER in shared_lib_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False


def is_xwrapper_anybody(xwrapper_path: Path = XWRAPPER_CONFIG) -> bool:
    if not xwrapper_path.is_file():
        return True
    try:
        for line in xwrapper_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.strip() == "allowed_users=anybody":
                return True
    except OSError:
        pass
    return False


def is_lightdm_autologin_enabled(
    username: Optional[str] = None,
    conf_dir: Path = LIGHTDM_CONF_DIR,
    main_conf: Path = LIGHTDM_MAIN_CONF,
) -> bool:
    """Detect whether LightDM autologin-user is configured (for username or any non-empty user)."""
    files: list[Path] = []
    if main_conf.is_file():
        files.append(main_conf)
    if conf_dir.is_dir():
        files.extend(sorted(conf_dir.glob("*.conf")))

    autologin_user: Optional[str] = None
    for cfg in files:
        try:
            for raw_line in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == "autologin-user":
                    autologin_user = v.strip()
        except OSError:
            continue

    if not autologin_user:
        return False
    if username:
        return autologin_user == username
    return True


def get_lock_on_login_path(home_dir: Optional[Path] = None) -> Path:
    home = home_dir or Path.home()
    return home / ".config" / "autostart" / LOCK_ON_LOGIN_AUTOSTART_NAME


def is_lock_on_login_enabled(home_dir: Optional[Path] = None) -> bool:
    return get_lock_on_login_path(home_dir).exists()


def set_lock_on_login(enabled: bool, home_dir: Optional[Path] = None) -> tuple[bool, str]:
    """Enable or disable automatic Cinnamon screen lock right after login."""
    path = get_lock_on_login_path(home_dir)
    try:
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            entry = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Cinammon Addon - Lock Screen on Login\n"
                "Comment=Lock Cinnamon screen right after auto-login so Remote Desktop (:0) is ready while keeping physical access locked\n"
                "Exec=sh -c 'sleep 2 && cinnamon-screensaver-command -l'\n"
                "X-GNOME-Autostart-enabled=true\n"
                "NoDisplay=true\n"
            )
            path.write_text(entry, encoding="utf-8")
            path.chmod(0o644)
            return True, f"로그인 직후 자동 화면 잠금을 활성화했습니다: {path}"
        if path.exists():
            path.unlink()
        return True, "로그인 직후 자동 화면 잠금을 해제했습니다."
    except OSError as exc:
        return False, f"자동 화면 잠금 설정 실패: {exc}"


def is_host_registered(config_dir: Path = CRD_CONFIG_DIR) -> bool:
    return config_dir.is_dir() and any(config_dir.glob("host#*.json"))


def get_host_owner(config_dir: Path = CRD_CONFIG_DIR) -> Optional[str]:
    """Return the Google account this PC is registered under. No other field is kept or logged."""
    if not config_dir.is_dir():
        return None
    for path in sorted(config_dir.glob("host#*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            owner = data.get("host_owner_email") or data.get("host_owner")
            if isinstance(owner, str) and "@" in owner:
                return owner
    return None


def get_setup_steps(status: CrdStatus) -> list[bool]:
    """Return whether guided steps 1-4 are finished, in order.

    A step only counts once every step before it is finished. Step 5 (connecting from
    another device) cannot be checked from this PC, so it is not included.
    """
    checks = (
        status.installed,
        status.display0_patched,
        status.host_registered,
        status.service_active and status.service_enabled,
    )
    steps: list[bool] = []
    for done in checks:
        steps.append(done and all(steps))
    return steps


def open_registration_terminal() -> bool:
    """Open a terminal for pasting Google's registration command.

    The command holds a one-time sign-in code, so HISTFILE is emptied to keep it out of
    ~/.bash_history. The addon itself never sees the command.
    """
    guide = (
        "등록 페이지에서 복사한 Debian Linux 명령을 붙여넣으세요.",
        "  붙여넣기: Ctrl+Shift+V, 실행: Enter",
        "  이어서 6자리 이상의 PIN을 두 번 입력합니다. 입력하는 숫자는 화면에 보이지 않습니다.",
        "  이 창의 명령은 기록에 남지 않습니다. 끝나면 창을 닫으세요.",
    )
    shell_cmd = "printf '%s\\n' " + " ".join(shlex.quote(line) for line in guide) + " ''; HISTFILE= exec bash -i"
    cmd = find_terminal_command(shell_cmd)
    return cmd is not None and launch_detached(cmd)


def _detect_active_host_display() -> Optional[str]:
    res = run_sync(["pgrep", "-f", "chrome-remote-desktop-host"])
    if not res.ok:
        return None
    for pid_str in res.stdout.splitlines():
        pid_str = pid_str.strip()
        if not pid_str.isdigit():
            continue
        env_path = Path(f"/proc/{pid_str}/environ")
        if not env_path.is_file():
            continue
        try:
            for item in env_path.read_bytes().decode("utf-8", errors="ignore").split("\0"):
                if item.startswith("DISPLAY="):
                    return item.split("=", 1)[1]
        except OSError:
            continue
    return None


def get_status(
    username: Optional[str] = None,
    shared_lib_path: Path = CRD_SHARED_LIB,
    config_dir: Path = CRD_CONFIG_DIR,
    session_file: Path = CRD_SESSION_FILE,
    xwrapper_path: Path = XWRAPPER_CONFIG,
) -> CrdStatus:
    user = username or current_username()
    installed, version, held = _detect_package()
    svc = f"chrome-remote-desktop@{user}.service"
    active = run_sync(["systemctl", "is-active", svc]).stdout.strip() == "active"
    enabled = run_sync(["systemctl", "is-enabled", svc]).stdout.strip() == "enabled"
    session_ready = session_file.is_file() and "dbus-run-session" in session_file.read_text(
        encoding="utf-8", errors="ignore"
    )

    return CrdStatus(
        username=user,
        installed=installed,
        version=version,
        held=held,
        service_active=active,
        service_enabled=enabled,
        host_registered=is_host_registered(config_dir),
        display0_patched=is_display0_patched(shared_lib_path),
        xwrapper_anybody=is_xwrapper_anybody(xwrapper_path),
        session_script_ready=session_ready,
        active_host_display=_detect_active_host_display(),
        lightdm_autologin_enabled=is_lightdm_autologin_enabled(user),
        lock_on_login_enabled=is_lock_on_login_enabled(),
        host_owner=get_host_owner(config_dir),
    )


def ensure_session_script(session_file: Path = CRD_SESSION_FILE) -> tuple[bool, str]:
    """Write ~/.chrome-remote-desktop-session using isolated D-Bus for virtual :20 fallback."""
    content = (
        "unset DBUS_SESSION_BUS_ADDRESS\n"
        "unset XDG_SESSION_ID\n"
        "exec dbus-run-session -- /usr/bin/cinnamon-session-cinnamon2d\n"
    )
    try:
        session_file.write_text(content, encoding="utf-8")
        session_file.chmod(0o755)
        return True, f"독립 D-Bus 가상 세션 폴백 스크립트 저장 완료: {session_file}"
    except OSError as exc:
        return False, f"세션 스크립트 저장 실패: {exc}"


def read_manual_text(manual_path: Path = MANUAL_DOC_PATH) -> str:
    if manual_path.is_file():
        return manual_path.read_text(encoding="utf-8", errors="ignore")
    return "매뉴얼 문서를 찾을 수 없습니다."


def build_install_crd_cmd(local_deb: Optional[Path] = None, username: Optional[str] = None) -> list[str]:
    user = username or current_username()
    if local_deb is not None:
        return build_privileged_cmd("install-crd", user, str(local_deb.resolve()))
    return build_privileged_cmd("install-crd", user)


def build_remove_crd_cmd(username: Optional[str] = None) -> list[str]:
    return build_privileged_cmd("remove-crd", username or current_username())


def build_patch_display0_cmd(username: Optional[str] = None) -> list[str]:
    return build_privileged_cmd("patch-crd-display0", username or current_username())


def build_restore_virtual_cmd(username: Optional[str] = None) -> list[str]:
    return build_privileged_cmd("restore-crd-virtual", username or current_username())


def build_service_cmd(action: str, username: Optional[str] = None) -> list[str]:
    if action not in ("start", "restart", "stop", "enable", "disable", "enable-now"):
        raise ValueError(f"지원하지 않는 서비스 동작입니다: {action}")
    return build_privileged_cmd("crd-service", action, username or current_username())


def build_lightdm_autologin_cmd(enabled: bool, username: Optional[str] = None) -> list[str]:
    mode = "enable" if enabled else "disable"
    return build_privileged_cmd("set-lightdm-autologin", mode, username or current_username())


def open_url(url: str) -> bool:
    opener = shutil.which("google-chrome-stable") or shutil.which("xdg-open")
    if not opener:
        return False
    return launch_detached([opener, url])
