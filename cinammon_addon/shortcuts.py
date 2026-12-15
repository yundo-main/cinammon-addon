#!/usr/bin/env python3
"""Cinnamon system shortcuts, Windows-style presets, and user custom shortcut management."""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from . import keybindings, taskmgr
from .runner import run_sync

SCHEMA_MEDIA_KEYS = "org.cinnamon.desktop.keybindings.media-keys"
SCHEMA_WM = "org.cinnamon.desktop.keybindings.wm"
CUSTOM_SHORTCUT_PREFIX = "cinammon-addon-sc-"
SOUND_APPLET_SPICE_DIR = Path.home() / ".config" / "cinnamon" / "spices" / "sound@cinnamon.org"


@dataclass(frozen=True)
class SystemShortcutSpec:
    key_id: str
    label: str
    schema: str
    gsettings_key: str
    description: str


@dataclass(frozen=True)
class WindowsPresetSpec:
    preset_id: str
    label: str
    description: str
    schema: str
    gsettings_key: str
    accel: str


SYSTEM_SHORTCUTS: tuple[SystemShortcutSpec, ...] = (
    SystemShortcutSpec(
        key_id="area_clip",
        label="영역 지정 캡처 (클립보드 복사)",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="area-screenshot-clip",
        description="드래그한 영역을 클립보드에 복사 (바로 Ctrl+V 붙여넣기)",
    ),
    SystemShortcutSpec(
        key_id="area_file",
        label="영역 지정 캡처 (파일 저장)",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="area-screenshot",
        description="드래그한 영역을 사진 폴더에 PNG 파일로 저장",
    ),
    SystemShortcutSpec(
        key_id="screen_clip",
        label="전체 화면 캡처 (클립보드 복사)",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="screenshot-clip",
        description="전체 화면을 클립보드에 복사",
    ),
    SystemShortcutSpec(
        key_id="window_clip",
        label="현재 창 캡처 (클립보드 복사)",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="window-screenshot-clip",
        description="활성 창을 클립보드에 복사",
    ),
    SystemShortcutSpec(
        key_id="terminal",
        label="터미널 열기",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="terminal",
        description="기본 터미널 실행",
    ),
    SystemShortcutSpec(
        key_id="files",
        label="파일 탐색기(Nemo) 열기",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="home",
        description="홈 폴더 파일 탐색기 열기",
    ),
    SystemShortcutSpec(
        key_id="lock",
        label="화면 잠금",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="screensaver",
        description="데스크톱 화면 즉시 잠금",
    ),
    SystemShortcutSpec(
        key_id="run_dialog",
        label="명령 실행 창",
        schema=SCHEMA_WM,
        gsettings_key="panel-run-dialog",
        description="빠른 명령 실행 대화상자 열기",
    ),
    SystemShortcutSpec(
        key_id="show_desktop",
        label="바탕화면 보기",
        schema=SCHEMA_WM,
        gsettings_key="show-desktop",
        description="열린 창 최소화 및 바탕화면 표시",
    ),
)

WINDOWS_PRESETS: tuple[WindowsPresetSpec, ...] = (
    WindowsPresetSpec(
        preset_id="win_shift_s",
        label="Win + Shift + S  →  영역 지정 캡처 (클립보드 복사)",
        description="소리 애플릿의 기본 Win+Shift+S 충돌을 자동 해제하고 영역 캡처(클립보드)에 연결합니다.",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="area-screenshot-clip",
        accel="<Shift><Super>s",
    ),
    WindowsPresetSpec(
        preset_id="win_l",
        label="Win + L  →  화면 잠금",
        description="기존 Ctrl+Alt+L과 함께 Windows와 동일한 Win+L 화면 잠금을 추가합니다.",
        schema=SCHEMA_MEDIA_KEYS,
        gsettings_key="screensaver",
        accel="<Super>l",
    ),
    WindowsPresetSpec(
        preset_id="win_r",
        label="Win + R  →  명령 실행 창",
        description="기존 Alt+F2와 함께 Windows와 동일한 Win+R 실행 창을 추가합니다.",
        schema=SCHEMA_WM,
        gsettings_key="panel-run-dialog",
        accel="<Super>r",
    ),
)


def _parse_strv(raw: str) -> list[str]:
    cleaned = raw.strip()
    if cleaned in ("@as []", "[]", ""):
        return []
    return re.findall(r"'([^']*)'", cleaned)


def get_binding_list(schema: str, key: str) -> list[str]:
    try:
        from gi.repository import Gio

        return list(Gio.Settings.new(schema).get_strv(key))
    except Exception:
        res = run_sync(["gsettings", "get", schema, key])
        return _parse_strv(res.stdout) if res.ok else []


def set_binding_list(schema: str, key: str, values: Iterable[str]) -> tuple[bool, str]:
    deduped: list[str] = []
    for v in values:
        clean = v.strip()
        if clean and clean not in deduped:
            deduped.append(clean)
    try:
        from gi.repository import Gio

        s = Gio.Settings.new(schema)
        s.set_strv(key, deduped)
        Gio.Settings.sync()
        return True, f"단축키 적용 완료 ({key}: {', '.join(deduped) or '미지정'})"
    except Exception:
        formatted = "[" + ", ".join(f"'{v}'" for v in deduped) + "]"
        res = run_sync(["gsettings", "set", schema, key, formatted])
        if res.ok:
            return True, f"단축키 적용 완료 ({key})"
        return False, f"단축키 저장 실패: {res.stderr.strip()}"


def reset_binding(schema: str, key: str) -> tuple[bool, str]:
    try:
        from gi.repository import Gio

        s = Gio.Settings.new(schema)
        s.reset(key)
        Gio.Settings.sync()
        return True, f"기본값으로 복원했습니다: {key}"
    except Exception:
        res = run_sync(["gsettings", "reset", schema, key])
        return (True, f"기본값으로 복원했습니다: {key}") if res.ok else (False, res.stderr.strip())


def _normalize_accel_key(accel: str) -> str:
    """Normalize modifier order (e.g. <Super><Shift>s == <Shift><Super>s) for comparison."""
    mods = sorted(m.lower() for m in re.findall(r"<[^>]+>", accel))
    key = re.sub(r"<[^>]+>", "", accel).strip().lower()
    return "".join(mods) + key


def toggle_accel_in_list(current: list[str], accel: str, enabled: bool) -> list[str]:
    """Pure helper that adds or removes a single accelerator while preserving others."""
    target_norm = _normalize_accel_key(accel)
    filtered = [item for item in current if _normalize_accel_key(item) != target_norm]
    if enabled:
        filtered.append(accel)
    return filtered


def resolve_sound_applet_conflict(
    release: bool,
    spice_dir: Path = SOUND_APPLET_SPICE_DIR,
) -> Optional[str]:
    """Unbind or restore <Shift><Super>s in Cinnamon's built-in sound@cinnamon.org applet."""
    if not spice_dir.is_dir():
        return None
    target_norm = _normalize_accel_key("<Shift><Super>s")
    changed = False
    for cfg_file in sorted(spice_dir.glob("*.json")):
        try:
            data = json.loads(cfg_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        key_open = data.get("keyOpen")
        if not isinstance(key_open, dict):
            continue
        cur_val = str(key_open.get("value", ""))
        if release:
            parts = [p for p in cur_val.split("::") if p and _normalize_accel_key(p) != target_norm]
            new_val = "::".join(parts)
            if new_val != cur_val:
                key_open["value"] = new_val
                cfg_file.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
                changed = True
        else:
            if not cur_val.strip() and key_open.get("default"):
                key_open["value"] = key_open["default"]
                cfg_file.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
                changed = True

    if changed:
        return "소리 애플릿(sound@cinnamon.org)의 Win+Shift+S 충돌을 해제했습니다." if release else "소리 애플릿 단축키를 복원했습니다."
    return None


def is_windows_preset_enabled(preset: WindowsPresetSpec) -> bool:
    current = get_binding_list(preset.schema, preset.gsettings_key)
    target_norm = _normalize_accel_key(preset.accel)
    return any(_normalize_accel_key(item) == target_norm for item in current)


def set_windows_preset(preset: WindowsPresetSpec, enabled: bool) -> tuple[bool, str]:
    extra_note = ""
    if preset.preset_id == "win_shift_s":
        note = resolve_sound_applet_conflict(release=enabled)
        if note:
            extra_note = f" ({note})"

    current = get_binding_list(preset.schema, preset.gsettings_key)
    updated = toggle_accel_in_list(current, preset.accel, enabled)
    ok, msg = set_binding_list(preset.schema, preset.gsettings_key, updated)
    if not ok:
        return False, msg
    state_word = "활성화" if enabled else "해제"
    return True, f"{preset.label} — {state_word} 완료{extra_note}"


def apply_all_windows_presets() -> tuple[bool, list[str]]:
    logs: list[str] = []
    all_ok = True
    for preset in WINDOWS_PRESETS:
        ok, msg = set_windows_preset(preset, True)
        logs.append(msg)
        if not ok:
            all_ok = False
    ok_tm, msg_tm = taskmgr.enable_taskmgr_shortcut()
    logs.append(msg_tm)
    if not ok_tm:
        all_ok = False
    return all_ok, logs


def set_primary_system_shortcut(spec: SystemShortcutSpec, accel: str) -> tuple[bool, str]:
    """Set the primary accelerator for a Cinnamon system shortcut while keeping secondary bindings."""
    current = get_binding_list(spec.schema, spec.gsettings_key)
    clean = accel.strip()
    if not clean:
        return set_binding_list(spec.schema, spec.gsettings_key, [])
    others = [item for item in current[1:] if item.lower() != clean.lower()]
    return set_binding_list(spec.schema, spec.gsettings_key, [clean, *others])


def list_user_custom_shortcuts() -> list[keybindings.CustomBinding]:
    """List custom app/command shortcuts created via this tab (excluding macros & taskmgr)."""
    items: list[keybindings.CustomBinding] = []
    for bid in keybindings.get_custom_list():
        if not bid.startswith(CUSTOM_SHORTCUT_PREFIX):
            continue
        item = keybindings.get_custom_binding(bid)
        if item is not None:
            items.append(item)
    items.sort(key=lambda b: b.name.lower())
    return items


def save_user_custom_shortcut(
    name: str,
    command: str,
    accel: str,
    binding_id: Optional[str] = None,
) -> tuple[bool, str, Optional[str]]:
    clean_name = name.strip()
    clean_cmd = command.strip()
    if not clean_name:
        return False, "단축키 이름을 입력해 주세요.", None
    if not clean_cmd:
        return False, "실행할 명령어 또는 앱 경로를 입력해 주세요.", None

    bid = binding_id or f"{CUSTOM_SHORTCUT_PREFIX}{uuid.uuid4().hex[:8]}"
    bindings = [accel.strip()] if accel.strip() else []
    ok, msg = keybindings.upsert_custom_binding(
        binding_id=bid,
        name=clean_name,
        command=clean_cmd,
        bindings=bindings,
    )
    return ok, msg, (bid if ok else None)


def delete_user_custom_shortcut(binding_id: str) -> tuple[bool, str]:
    if not binding_id.startswith(CUSTOM_SHORTCUT_PREFIX):
        return False, "이 탭에서 생성한 사용자 단축키만 삭제할 수 있습니다."
    return keybindings.remove_custom_binding(binding_id)
