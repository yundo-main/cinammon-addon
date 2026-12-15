#!/usr/bin/env python3
"""Cinnamon custom keyboard shortcut (GSettings) management helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Optional

from .runner import run_sync

KEYBINDINGS_SCHEMA = "org.cinnamon.desktop.keybindings"
CUSTOM_LIST_KEY = "custom-list"
CUSTOM_ITEM_SCHEMA = "org.cinnamon.desktop.keybindings.custom-keybinding"
CUSTOM_ITEM_PATH_PREFIX = "/org/cinnamon/desktop/keybindings/custom-keybindings/"


@dataclass
class CustomBinding:
    binding_id: str
    name: str
    command: str
    bindings: list[str]


def _item_path(binding_id: str) -> str:
    return f"{CUSTOM_ITEM_PATH_PREFIX}{binding_id}/"


def _parse_gsettings_strv(raw: str) -> list[str]:
    cleaned = raw.strip()
    if cleaned in ("@as []", "[]", ""):
        return []
    return re.findall(r"'([^']*)'", cleaned)


def get_custom_list() -> list[str]:
    try:
        from gi.repository import Gio

        settings = Gio.Settings.new(KEYBINDINGS_SCHEMA)
        return list(settings.get_strv(CUSTOM_LIST_KEY))
    except Exception:
        res = run_sync(["gsettings", "get", KEYBINDINGS_SCHEMA, CUSTOM_LIST_KEY])
        return _parse_gsettings_strv(res.stdout) if res.ok else []


def set_custom_list(ids: Iterable[str]) -> bool:
    deduped: list[str] = []
    for item in ids:
        if item and item not in deduped:
            deduped.append(item)

    try:
        from gi.repository import Gio

        settings = Gio.Settings.new(KEYBINDINGS_SCHEMA)
        settings.set_strv(CUSTOM_LIST_KEY, deduped)
        Gio.Settings.sync()
        return True
    except Exception:
        formatted = "[" + ", ".join(f"'{i}'" for i in deduped) + "]"
        res = run_sync(["gsettings", "set", KEYBINDINGS_SCHEMA, CUSTOM_LIST_KEY, formatted])
        return res.ok


def get_custom_binding(binding_id: str) -> Optional[CustomBinding]:
    if binding_id not in get_custom_list():
        return None
    path = _item_path(binding_id)
    try:
        from gi.repository import Gio

        s = Gio.Settings.new_with_path(CUSTOM_ITEM_SCHEMA, path)
        return CustomBinding(
            binding_id=binding_id,
            name=s.get_string("name"),
            command=s.get_string("command"),
            bindings=list(s.get_strv("binding")),
        )
    except Exception:
        schema_spec = f"{CUSTOM_ITEM_SCHEMA}:{path}"
        r_name = run_sync(["gsettings", "get", schema_spec, "name"])
        r_cmd = run_sync(["gsettings", "get", schema_spec, "command"])
        r_bind = run_sync(["gsettings", "get", schema_spec, "binding"])
        if not (r_name.ok and r_cmd.ok and r_bind.ok):
            return None
        return CustomBinding(
            binding_id=binding_id,
            name=r_name.stdout.strip().strip("'"),
            command=r_cmd.stdout.strip().strip("'"),
            bindings=_parse_gsettings_strv(r_bind.stdout),
        )


def upsert_custom_binding(
    binding_id: str,
    name: str,
    command: str,
    bindings: list[str],
) -> tuple[bool, str]:
    """Create or update a Cinnamon custom keybinding."""
    path = _item_path(binding_id)
    clean_bindings = [b.strip() for b in bindings if b.strip()]
    try:
        from gi.repository import Gio

        s = Gio.Settings.new_with_path(CUSTOM_ITEM_SCHEMA, path)
        s.set_string("name", name)
        s.set_string("command", command)
        s.set_strv("binding", clean_bindings)

        ids = get_custom_list()
        if binding_id not in ids:
            ids.append(binding_id)
        set_custom_list(ids)
        Gio.Settings.sync()
        return True, f"단축키 등록 완료: {name} ({', '.join(clean_bindings) or '미지정'})"
    except Exception as exc:
        return False, f"단축키 저장 실패: {exc}"


def remove_custom_binding(binding_id: str) -> tuple[bool, str]:
    """Remove a Cinnamon custom keybinding and reset its schema keys."""
    ids = get_custom_list()
    if binding_id in ids:
        ids = [i for i in ids if i != binding_id]
        set_custom_list(ids)

    path = _item_path(binding_id)
    try:
        from gi.repository import Gio

        s = Gio.Settings.new_with_path(CUSTOM_ITEM_SCHEMA, path)
        for key in ("name", "command", "binding"):
            s.reset(key)
        Gio.Settings.sync()
        return True, f"단축키 제거 완료: {binding_id}"
    except Exception as exc:
        return False, f"단축키 제거 실패: {exc}"


def sync_prefixed_bindings(prefix: str, desired: list[CustomBinding]) -> tuple[bool, str]:
    """Replace all Cinnamon custom keybindings starting with `prefix` with `desired`."""
    current_ids = get_custom_list()
    desired_ids = {item.binding_id for item in desired}

    for existing_id in list(current_ids):
        if existing_id.startswith(prefix) and existing_id not in desired_ids:
            remove_custom_binding(existing_id)

    for item in desired:
        ok, msg = upsert_custom_binding(
            binding_id=item.binding_id,
            name=item.name,
            command=item.command,
            bindings=item.bindings,
        )
        if not ok:
            return False, msg

    return True, f"Cinnamon 단축키 {len(desired)}건을 동기화했습니다."
