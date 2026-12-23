#!/usr/bin/env python3
"""Korean/English toggle key mapping and fcitx/fcitx5 responsiveness optimization."""

from __future__ import annotations

import os
import re
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Optional

from .runner import CommandResult, build_privileged_cmd, launch_detached, run_sync

XKB_SCHEMA = "org.gnome.libgnomekbd.keyboard"
XKB_OPTIONS_KEY = "options"
CINNAMON_INPUT_SOURCES_SCHEMA = "org.cinnamon.desktop.input-sources"
KB_PERIPHERALS_SCHEMA = "org.cinnamon.desktop.peripherals.keyboard"
IBUS_GENERAL_SCHEMA = "org.freedesktop.ibus.general"
IBUS_HANGUL_SCHEMA = "org.freedesktop.ibus.engine.hangul"
OPT_RALT_HANGUL = "korean\tkorean:ralt_hangul"
OPT_RCTRL_HANJA = "korean\tkorean:rctrl_hanja"
MENU_KEYCODE = 135
MENU_KEY_AUTOSTART_NAME = "cinammon-addon-disable-menu-key.desktop"
KEY_REPEAT_AUTOSTART_NAME = "cinammon-addon-key-repeat.desktop"
MENU_KEY_DISABLE_EXPR = f"keycode {MENU_KEYCODE} = NoSymbol NoSymbol NoSymbol"
MENU_KEY_RESTORE_EXPR = f"keycode {MENU_KEYCODE} = Menu NoSymbol Menu"


@dataclass
class HangulStatus:
    active_im_config: str
    running_im: str
    fcitx5_installed: bool
    fcitx5_hangul_installed: bool
    ibus_hangul_installed: bool
    cinnamon_menu_hangul_enabled: bool
    ralt_hangul_enabled: bool
    rctrl_hanja_enabled: bool
    menu_key_disabled: bool
    key_repeat_x11_on: Optional[bool]
    key_repeat_guard_enabled: bool
    xkb_options: list[str]
    fcitx5_optimized: bool
    fcitx4_optimized: bool


def _is_pkg_installed(pkg_name: str) -> bool:
    res = run_sync(["dpkg-query", "-W", "-f=${Status}", pkg_name])
    return res.ok and "ok installed" in res.stdout


def get_xkb_options() -> list[str]:
    """Read Cinnamon XKB options from GSettings."""
    try:
        from gi.repository import Gio

        settings = Gio.Settings.new(XKB_SCHEMA)
        return list(settings.get_strv(XKB_OPTIONS_KEY))
    except Exception:
        res = run_sync(["gsettings", "get", XKB_SCHEMA, XKB_OPTIONS_KEY])
        if not res.ok:
            return []
        raw = res.stdout.strip()
        if raw in ("@as []", "[]"):
            return []
        return re.findall(r"'([^']*)'", raw)


def set_xkb_options(options: Iterable[str], apply_now: bool = True) -> tuple[bool, str]:
    """Persist Cinnamon XKB options in GSettings and optionally apply immediately via setxkbmap."""
    deduped: list[str] = []
    for opt in options:
        if opt and opt not in deduped:
            deduped.append(opt)

    saved = False
    try:
        from gi.repository import Gio

        settings = Gio.Settings.new(XKB_SCHEMA)
        settings.set_strv(XKB_OPTIONS_KEY, deduped)
        Gio.Settings.sync()
        saved = True
    except Exception:
        formatted = "[" + ", ".join(f"'{o}'" for o in deduped) + "]"
        res = run_sync(["gsettings", "set", XKB_SCHEMA, XKB_OPTIONS_KEY, formatted])
        saved = res.ok
        if not saved:
            return False, f"GSettings 저장 실패: {res.stderr.strip()}"

    if apply_now and shutil.which("setxkbmap") and os.environ.get("DISPLAY"):
        xkb_flags = [o.split("\t", 1)[-1] for o in deduped]
        # Keep Cinnamon 6.x input-sources xkb-options in sync so KeyboardManager doesn't drop korean:* flags.
        _sync_cinnamon_xkb_options(xkb_flags)
        cmd = ["setxkbmap", "-option", ""]
        for flag in xkb_flags:
            cmd.extend(["-option", flag])
        res = run_sync(cmd)
        if not res.ok:
            return saved, f"설정은 저장되었으나 즉시 반영(setxkbmap) 실패: {res.stderr.strip()}"
        # Re-apply Menu key disable because setxkbmap resets xmodmap overrides.
        if is_menu_key_disabled():
            apply_menu_key_xmodmap(True)

    return saved, "XKB 한영/한자 키 매핑이 적용되었습니다."


def _sync_cinnamon_xkb_options(xkb_flags: list[str]) -> None:
    try:
        from gi.repository import Gio

        s = Gio.Settings.new(CINNAMON_INPUT_SOURCES_SCHEMA)
        s.set_strv("xkb-options", xkb_flags)
        Gio.Settings.sync()
    except Exception:
        formatted = "[" + ", ".join(f"'{f}'" for f in xkb_flags) + "]"
        run_sync(["gsettings", "set", CINNAMON_INPUT_SOURCES_SCHEMA, "xkb-options", formatted])


def is_cinnamon_menu_hangul_enabled() -> bool:
    """Check whether Cinnamon's internal IBus shell input-sources includes ('ibus', 'hangul')."""
    res = run_sync(["gsettings", "get", CINNAMON_INPUT_SOURCES_SCHEMA, "sources"])
    if not res.ok:
        return False
    return "('ibus', 'hangul')" in res.stdout


def set_cinnamon_menu_hangul(enabled: bool) -> tuple[bool, str]:
    """Enable or disable Hangul input inside Cinnamon's App Menu / Run dialog (IBus shell)."""
    if enabled:
        if not _is_pkg_installed("ibus-hangul"):
            return False, "ibus-hangul 패키지가 설치되어 있지 않습니다. (`sudo apt install ibus-hangul`)"

        run_sync(["gsettings", "set", IBUS_HANGUL_SCHEMA, "switch-keys", "Hangul"])
        run_sync(["gsettings", "set", IBUS_HANGUL_SCHEMA, "initial-input-mode", "latin"])
        run_sync(["gsettings", "set", IBUS_GENERAL_SCHEMA, "preload-engines", "['hangul']"])
        res = run_sync(
            ["gsettings", "set", CINNAMON_INPUT_SOURCES_SCHEMA, "sources", "[('ibus', 'hangul')]"]
        )
        if not res.ok:
            return False, f"Cinnamon 입력 소스 설정 실패: {res.stderr.strip()}"
        # Ensure korean:ralt_hangul is preserved in Cinnamon xkb-options too
        xkb_flags = [o.split("\t", 1)[-1] for o in get_xkb_options()]
        if "korean:ralt_hangul" not in xkb_flags:
            xkb_flags.append("korean:ralt_hangul")
        _sync_cinnamon_xkb_options(xkb_flags)
        return True, "Cinnamon 앱 메뉴·실행창에서 한영키 입력을 활성화했습니다."

    res = run_sync(
        ["gsettings", "set", CINNAMON_INPUT_SOURCES_SCHEMA, "sources", "[('xkb', 'kr+kr104')]"]
    )
    if not res.ok:
        return False, f"Cinnamon 입력 소스 복원 실패: {res.stderr.strip()}"
    return True, "Cinnamon 앱 메뉴 입력 소스를 기본값(xkb kr+kr104)으로 복원했습니다."


def update_korean_xkb_keys(
    ralt_hangul: bool,
    rctrl_hanja: bool,
    apply_now: bool = True,
) -> tuple[bool, str]:
    """Toggle Korean right-Alt Hangul and right-Ctrl Hanja XKB options."""
    current = get_xkb_options()
    # Preserve all non-target options; remove conflicting korean:ralt_* / korean:rctrl_* when toggling.
    filtered = [
        opt
        for opt in current
        if opt not in (OPT_RALT_HANGUL, OPT_RCTRL_HANJA)
    ]
    if ralt_hangul:
        filtered.append(OPT_RALT_HANGUL)
    if rctrl_hanja:
        filtered.append(OPT_RCTRL_HANJA)
    return set_xkb_options(filtered, apply_now=apply_now)


def get_menu_key_autostart_path(home_dir: Optional[Path] = None) -> Path:
    """Return autostart desktop entry path used to persist Menu key disablement."""
    home = home_dir or Path.home()
    return home / ".config" / "autostart" / MENU_KEY_AUTOSTART_NAME


def is_menu_key_disabled(home_dir: Optional[Path] = None) -> bool:
    """Check whether persistent right Menu key (keycode 135) disablement is enabled."""
    return get_menu_key_autostart_path(home_dir).exists()


def apply_menu_key_xmodmap(disabled: bool) -> tuple[bool, str]:
    """Immediately disable or restore the right Menu key (keycode 135) via xmodmap."""
    if not shutil.which("xmodmap"):
        return False, "xmodmap 명령을 찾을 수 없습니다. (x11-xserver-utils 패키지 필요)"
    if not os.environ.get("DISPLAY"):
        return True, "현재 그래픽 세션(DISPLAY)이 없어 자동시작 설정만 반영했습니다."
    expr = MENU_KEY_DISABLE_EXPR if disabled else MENU_KEY_RESTORE_EXPR
    res = run_sync(["xmodmap", "-e", expr])
    if not res.ok:
        return False, f"xmodmap 적용 실패: {res.stderr.strip()}"
    return True, "xmodmap 즉시 반영 완료"


def set_menu_key_disabled(
    disabled: bool,
    home_dir: Optional[Path] = None,
    apply_now: bool = True,
) -> tuple[bool, str]:
    """Enable or disable persistent suppression of the right Menu (context menu) key."""
    autostart_path = get_menu_key_autostart_path(home_dir)
    if disabled:
        autostart_path.parent.mkdir(parents=True, exist_ok=True)
        entry = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Cinammon Addon - Disable Menu Key\n"
            "Comment=Disable right Menu (context menu) key (keycode 135)\n"
            f"Exec=sh -c 'sleep 3 && xmodmap -e \"{MENU_KEY_DISABLE_EXPR}\"'\n"
            "X-GNOME-Autostart-enabled=true\n"
            "X-GNOME-Autostart-Delay=2\n"
            "NoDisplay=true\n"
        )
        autostart_path.write_text(entry, encoding="utf-8")
        if apply_now:
            ok, msg = apply_menu_key_xmodmap(True)
            if not ok:
                return False, f"자동시작은 저장되었으나 즉시 반영 실패: {msg}"
        return True, "오른쪽 Menu 키(▤ 우클릭 메뉴 키)를 비활성화했습니다. (즉시 반영 및 로그인 시 자동 적용)"

    if autostart_path.exists():
        autostart_path.unlink()
    if apply_now:
        ok, msg = apply_menu_key_xmodmap(False)
        if not ok:
            return False, f"자동시작은 해제되었으나 즉시 복원 실패: {msg}"
    return True, "오른쪽 Menu 키(▤ 우클릭 메뉴 키)를 기본 동작으로 복원했습니다."


def get_key_repeat_autostart_path(home_dir: Optional[Path] = None) -> Path:
    home = home_dir or Path.home()
    return home / ".config" / "autostart" / KEY_REPEAT_AUTOSTART_NAME


def is_key_repeat_guard_enabled(home_dir: Optional[Path] = None) -> bool:
    return get_key_repeat_autostart_path(home_dir).exists()


def detect_x11_key_repeat() -> Optional[bool]:
    """Query X11 (xset q) to detect whether keyboard auto-repeat is actually ON."""
    if not shutil.which("xset") or not os.environ.get("DISPLAY"):
        return None
    res = run_sync(["xset", "q"])
    if not res.ok:
        return None
    m = re.search(r"auto repeat:\s*(on|off)", res.stdout, re.IGNORECASE)
    if not m:
        return None
    return m.group(1).lower() == "on"


def restore_key_repeat_now() -> tuple[bool, str]:
    """Immediately enable Cinnamon keyboard repeat and X11 auto-repeat (`xset r on`)."""
    run_sync(["gsettings", "set", KB_PERIPHERALS_SCHEMA, "repeat", "true"])
    if not shutil.which("xset"):
        return False, "xset 명령을 찾을 수 없습니다. (x11-xserver-utils 패키지 필요)"
    if not os.environ.get("DISPLAY"):
        return True, "Cinnamon 키 반복 설정을 활성화했습니다. (현재 DISPLAY 없음)"
    res = run_sync(["xset", "r", "on"])
    if not res.ok:
        return False, f"X11 키 반복(xset r on) 적용 실패: {res.stderr.strip()}"
    return True, "키 길게 누르기 연속 입력(백스페이스 등 Auto Repeat)을 즉시 복구했습니다."


def set_key_repeat_guard(
    enabled: bool,
    home_dir: Optional[Path] = None,
    apply_now: bool = True,
) -> tuple[bool, str]:
    """Enable/disable login autostart guard that restores X11 auto-repeat (e.g. after CRD :0 startup)."""
    autostart_path = get_key_repeat_autostart_path(home_dir)
    if enabled:
        autostart_path.parent.mkdir(parents=True, exist_ok=True)
        entry = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Cinammon Addon - Ensure Key Auto-Repeat\n"
            "Comment=Ensure X11 keyboard auto-repeat stays enabled (prevents CRD :0 from disabling BackSpace hold repeat)\n"
            "Exec=sh -c 'sleep 4 && xset r on'\n"
            "X-GNOME-Autostart-enabled=true\n"
            "X-GNOME-Autostart-Delay=2\n"
            "NoDisplay=true\n"
        )
        autostart_path.write_text(entry, encoding="utf-8")
        if apply_now:
            ok, msg = restore_key_repeat_now()
            if not ok:
                return False, f"자동복구 설정은 저장되었으나 즉시 반영 실패: {msg}"
        return True, "키 길게 누르기 연속 입력(Auto Repeat)을 켜고 로그인 자동 복구를 활성화했습니다."

    if autostart_path.exists():
        autostart_path.unlink()
    return True, "키 반복 로그인 자동 복구 설정을 해제했습니다."


def detect_im_config() -> str:
    """Return the user's configured input method from im-config."""
    if not shutil.which("im-config"):
        return "미설치"
    res = run_sync(["im-config", "-m"])
    if not res.ok:
        return "알 수 없음"
    lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
    # Line 1: default, Line 2: active, Line 3: user config
    if len(lines) >= 2 and lines[1] and lines[1] != "missing":
        return lines[1]
    return lines[0] if lines else "default"


def detect_running_im() -> str:
    """Detect currently running input method daemon."""
    for proc_name, label in (
        ("fcitx5", "fcitx5"),
        ("fcitx", "fcitx (4.x)"),
        ("ibus-daemon", "IBus"),
        ("kime", "kime"),
    ):
        res = run_sync(["pgrep", "-x", proc_name])
        if res.ok and res.stdout.strip():
            return label
    return "실행 중이 아님"


def _backup_file(path: Path) -> Optional[Path]:
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.name}.{stamp}.bak")
    shutil.copy2(path, backup)
    return backup


def update_ini_sections(
    text: str,
    updates: dict[str, dict[str, Optional[str]]],
) -> str:
    """Update INI-like sections/keys while preserving comments and unrelated keys.

    If a key's value is None, that key is removed from the section.
    If section is "", top-level keys (before any [Section]) are updated.
    """
    lines = text.splitlines()
    result: list[str] = []
    current_section = ""
    handled: dict[str, set[str]] = {sec: set() for sec in updates}

    def flush_missing(section: str) -> None:
        if section not in updates:
            return
        for key, value in updates[section].items():
            if value is not None and key not in handled[section]:
                result.append(f"{key}={value}")
                handled[section].add(key)

    for line in lines:
        stripped = line.strip()
        sec_match = re.match(r"^\[(.+)\]$", stripped)
        if sec_match:
            flush_missing(current_section)
            current_section = sec_match.group(1)
            result.append(line)
            continue

        if current_section in updates and stripped and not stripped.startswith("#") and "=" in line:
            key = line.split("=", 1)[0].strip()
            if key in updates[current_section]:
                new_val = updates[current_section][key]
                handled[current_section].add(key)
                if new_val is not None:
                    result.append(f"{key}={new_val}")
                continue

        result.append(line)

    flush_missing(current_section)

    # Append brand-new sections that did not exist in the original file.
    for section, kv in updates.items():
        if section == "":
            continue
        remaining = {k: v for k, v in kv.items() if v is not None and k not in handled[section]}
        if remaining:
            if result and result[-1].strip() != "":
                result.append("")
            result.append(f"[{section}]")
            for k, v in remaining.items():
                result.append(f"{k}={v}")

    return "\n".join(result) + "\n"


def _fcitx5_is_optimized(config_dir: Path) -> bool:
    cfg = config_dir / "config"
    if not cfg.exists():
        return False
    content = cfg.read_text(encoding="utf-8", errors="ignore")
    return (
        "ShowInputMethodInformation=False" in content
        and "PreloadInputMethod=True" in content
        and "0=Hangul" in content
    )


def _fcitx4_is_optimized(config_dir: Path) -> bool:
    cfg = config_dir / "config"
    if not cfg.exists():
        return False
    content = cfg.read_text(encoding="utf-8", errors="ignore")
    return (
        "TriggerKey=HANGUL" in content
        and "ShowInputWindowAfterTriggering=False" in content
    )


def get_status(home_dir: Optional[Path] = None) -> HangulStatus:
    home = home_dir or Path.home()
    xkb_opts = get_xkb_options()
    return HangulStatus(
        active_im_config=detect_im_config(),
        running_im=detect_running_im(),
        fcitx5_installed=_is_pkg_installed("fcitx5"),
        fcitx5_hangul_installed=_is_pkg_installed("fcitx5-hangul"),
        ibus_hangul_installed=_is_pkg_installed("ibus-hangul"),
        cinnamon_menu_hangul_enabled=is_cinnamon_menu_hangul_enabled(),
        ralt_hangul_enabled=OPT_RALT_HANGUL in xkb_opts,
        rctrl_hanja_enabled=OPT_RCTRL_HANJA in xkb_opts,
        menu_key_disabled=is_menu_key_disabled(home),
        key_repeat_x11_on=detect_x11_key_repeat(),
        key_repeat_guard_enabled=is_key_repeat_guard_enabled(home),
        xkb_options=xkb_opts,
        fcitx5_optimized=_fcitx5_is_optimized(home / ".config" / "fcitx5"),
        fcitx4_optimized=_fcitx4_is_optimized(home / ".config" / "fcitx"),
    )


def is_fcitx_session(env: Optional[Mapping[str, str]] = None) -> bool:
    """Whether this login session already points applications at fcitx."""
    return "fcitx" in (os.environ if env is None else env).get("XMODIFIERS", "")


def get_setup_steps(status: HangulStatus, fcitx_session: bool) -> list[bool]:
    """Return whether each of the four guided setup steps is finished, in order.

    A step only counts once every step before it is finished, so the first False is
    always the one to do next.
    """
    checks = (
        status.fcitx5_installed and status.fcitx5_hangul_installed and status.active_im_config == "fcitx5",
        status.ralt_hangul_enabled,
        status.fcitx5_optimized,
        fcitx_session and status.running_im == "fcitx5",
    )
    steps: list[bool] = []
    for ok in checks:
        steps.append(ok and all(steps))
    return steps


def request_logout() -> bool:
    """Open Cinnamon's own logout dialog, which asks before closing anything."""
    return launch_detached(["cinnamon-session-quit", "--logout"])


def optimize_fcitx5_config(
    home_dir: Optional[Path] = None,
    single_hangul_trigger: bool = True,
    disable_switch_popup: bool = True,
    share_state: str = "Program",
    word_commit: bool = False,
) -> tuple[bool, list[str]]:
    """Optimize fcitx5 & fcitx5-hangul config files for instant Korean/English switching."""
    home = home_dir or Path.home()
    cfg_dir = home / ".config" / "fcitx5"
    conf_dir = cfg_dir / "conf"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    conf_dir.mkdir(parents=True, exist_ok=True)

    logs: list[str] = []

    # 1. Main fcitx5 config
    main_cfg = cfg_dir / "config"
    old_main = main_cfg.read_text(encoding="utf-8", errors="ignore") if main_cfg.exists() else ""
    if main_cfg.exists():
        bak = _backup_file(main_cfg)
        if bak:
            logs.append(f"기존 설정 백업: {bak}")

    trigger_updates: dict[str, Optional[str]] = {"0": "Hangul"}
    if single_hangul_trigger:
        trigger_updates["1"] = None
        trigger_updates["2"] = None
    else:
        trigger_updates["1"] = "Control+space"

    behavior_updates: dict[str, Optional[str]] = {
        "ActiveByDefault": "False",
        "ShareInputState": share_state,
        "PreloadInputMethod": "True",
        "ShowInputMethodInformation": "False" if disable_switch_popup else "True",
        "showInputMethodInformationWhenFocusIn": "False",
        "CompactInputMethodInformation": "True",
        "ShowFirstInputMethodInformation": "False" if disable_switch_popup else "True",
    }

    new_main = update_ini_sections(
        old_main,
        {
            "Hotkey/TriggerKeys": trigger_updates,
            "Behavior": behavior_updates,
        },
    )
    main_cfg.write_text(new_main, encoding="utf-8")
    logs.append(f"fcitx5 메인 설정 최적화 완료: {main_cfg}")

    # 2. Hangul addon config
    hangul_cfg = conf_dir / "hangul.conf"
    old_hangul = hangul_cfg.read_text(encoding="utf-8", errors="ignore") if hangul_cfg.exists() else ""
    if hangul_cfg.exists():
        _backup_file(hangul_cfg)

    hangul_updates: dict[str, Optional[str]] = {
        "AutoReorder": "True",
        "WordCommit": "True" if word_commit else "False",
        "NonUSKeyboard": "False",
    }
    if "Keyboard=" not in old_hangul:
        hangul_updates["Keyboard"] = "Dubeolsik"

    new_hangul = update_ini_sections(old_hangul, {"": hangul_updates})
    hangul_cfg.write_text(new_hangul, encoding="utf-8")
    logs.append(f"fcitx5-hangul 설정 최적화 완료: {hangul_cfg}")

    # 3. Ensure profile has keyboard-us + hangul if missing
    profile_msg = ensure_fcitx5_profile(home_dir=home)
    if profile_msg:
        logs.append(profile_msg)

    return True, logs


def ensure_fcitx5_profile(home_dir: Optional[Path] = None) -> Optional[str]:
    """Ensure ~/.config/fcitx5/profile includes keyboard-us + hangul."""
    home = home_dir or Path.home()
    cfg_dir = home / ".config" / "fcitx5"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    profile_cfg = cfg_dir / "profile"
    if profile_cfg.exists() and "Name=hangul" in profile_cfg.read_text(encoding="utf-8", errors="ignore"):
        return None
    if profile_cfg.exists():
        _backup_file(profile_cfg)
    profile_text = (
        "[Groups/0]\n"
        "Name=Default\n"
        "Default Layout=us\n"
        "DefaultIM=hangul\n\n"
        "[Groups/0/Items/0]\n"
        "Name=keyboard-us\n"
        "Layout=\n\n"
        "[Groups/0/Items/1]\n"
        "Name=hangul\n"
        "Layout=\n\n"
        "[GroupOrder]\n"
        "0=Default\n"
    )
    profile_cfg.write_text(profile_text, encoding="utf-8")
    return f"fcitx5 한글 프로필 구성 완료: {profile_cfg}"


def optimize_fcitx4_config(
    home_dir: Optional[Path] = None,
    disable_switch_popup: bool = True,
) -> tuple[bool, list[str]]:
    """Optimize legacy fcitx 4.x config for lower toggle latency."""
    home = home_dir or Path.home()
    cfg_dir = home / ".config" / "fcitx"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    main_cfg = cfg_dir / "config"

    logs: list[str] = []
    old_text = main_cfg.read_text(encoding="utf-8", errors="ignore") if main_cfg.exists() else ""
    if main_cfg.exists():
        bak = _backup_file(main_cfg)
        if bak:
            logs.append(f"기존 fcitx4 설정 백업: {bak}")

    new_text = update_ini_sections(
        old_text,
        {
            "Hotkey": {
                "TriggerKey": "HANGUL",
                "SwitchKey": "Disabled",
                "InactivateKey": "Disabled",
                "ActivateKey": "Disabled",
            },
            "Program": {
                "DelayStart": "0",
                "ShareStateAmongWindow": "PerProgram",
            },
            "Appearance": {
                "ShowInputWindowAfterTriggering": "False" if disable_switch_popup else "True",
            },
        },
    )
    main_cfg.write_text(new_text, encoding="utf-8")
    logs.append(f"fcitx4 지연 제거 설정 완료: {main_cfg}")
    return True, logs


def build_install_fcitx5_cmd() -> list[str]:
    return build_privileged_cmd("install-fcitx5")


def switch_im_to_fcitx5() -> CommandResult:
    if not shutil.which("im-config"):
        return CommandResult(127, "", "im-config 명령을 찾을 수 없습니다.")
    return run_sync(["im-config", "-n", "fcitx5"])


def restart_active_im() -> tuple[bool, str]:
    """Restart running fcitx5 or fcitx4 daemon cleanly."""
    if shutil.which("fcitx5") and _is_pkg_installed("fcitx5"):
        im_cfg = detect_im_config()
        # If fcitx5 replaced legacy fcitx 4.x while ~/.xinputrc still points to 'fcitx',
        # repair im-config automatically so fcitx5 auto-starts after reboot.
        repaired_im = False
        if im_cfg == "fcitx" and not shutil.which("fcitx"):
            sw = switch_im_to_fcitx5()
            if sw.ok:
                im_cfg = "fcitx5"
                repaired_im = True

        if "fcitx5" in im_cfg or not shutil.which("fcitx") or run_sync(["pgrep", "-x", "fcitx5"]).ok:
            ensure_fcitx5_profile()
            run_sync(["pkill", "-x", "fcitx"])  # stop legacy fcitx4 if lingering
            if launch_detached(["fcitx5", "-r", "-d"]):
                if repaired_im:
                    return True, "im-config를 fcitx5로 자동 교정하고 fcitx5 입력기를 시작했습니다."
                return True, "fcitx5 입력기를 재시작했습니다."
            return False, "fcitx5 재시작에 실패했습니다."

    if shutil.which("fcitx") and run_sync(["pgrep", "-x", "fcitx"]).ok:
        if launch_detached(["fcitx", "-r", "-d"]):
            return True, "fcitx(4.x) 입력기를 재시작했습니다."
        return False, "fcitx(4.x) 재시작에 실패했습니다."

    return False, "실행 중인 fcitx/fcitx5 입력기가 없습니다. 로그아웃 후 다시 로그인해 주세요."
