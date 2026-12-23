#!/usr/bin/env python3
"""Tab: Cinnamon system shortcuts, Windows-style presets, and custom app shortcuts."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import keybindings, shortcuts, taskmgr, terminal_paste
from .widgets import ActionRow, HelpBanner, LogConsole, ShortcutCaptureButton, format_accel_label


def build_shortcuts_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "Windows 스타일 추천 단축키, 시스템 단축키, 사용자 앱 단축키를 관리합니다.",
            "• 키 캡처 방법: 단축키 버튼을 클릭한 뒤 원하는 키 조합을 누르세요 (ESC: 취소, BackSpace: 해제).\n"
            "• Win + Shift + S: 소리 애플릿의 기본 단축키 충돌을 자동으로 해제하고 영역 캡처(클립보드)에 연결합니다.\n"
            "• 적용한 단축키는 Cinnamon 시스템에 영구 저장되므로 애드온 창을 닫아도 계속 동작합니다.\n"
            "• 붙여넣기 특수문자 방지: 터미널에 붙여넣은 글 앞뒤에 200~나 ~가 남지 않게 합니다. 새로 여는 터미널부터 적용됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("단축키 설정 로그", height=120)

    # Section 1: Windows-style one-click shortcut presets
    win_sec = page.add_section("Windows 호환 추천 단축키")

    preset_switches: list[tuple[shortcuts.WindowsPresetSpec, Switch]] = []
    for preset in shortcuts.WINDOWS_PRESETS:
        sw = Switch(preset.label, tooltip=preset.description)
        win_sec.add_row(sw)
        preset_switches.append((preset, sw))

    taskmgr_sw = Switch(
        "Ctrl + Shift + Esc  →  작업관리자 (시스템 감시)",
        tooltip="Windows와 동일하게 Ctrl+Shift+Esc로 작업관리자를 실행합니다.",
    )
    win_sec.add_row(taskmgr_sw)

    win_action = ActionRow(
        "추천 단축키 일괄 적용",
        "기존 Linux Mint 단축키를 유지하면서 Windows 스타일 단축키를 함께 추가합니다.",
    )
    apply_all_win_btn = Gtk.Button(label="모두 켜기")
    apply_all_win_btn.set_tooltip_text("Win+Shift+S, Win+L, Win+R, Ctrl+Shift+Esc를 한 번에 모두 활성화합니다.")
    apply_all_win_btn.get_style_context().add_class("suggested-action")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("현재 Cinnamon에 저장된 단축키 상태를 다시 불러옵니다.")
    win_action.add_action(apply_all_win_btn)
    win_action.add_action(refresh_btn)
    win_sec.add_row(win_action)

    # Section 1.5: Terminal paste cleanup
    paste_sec = page.add_section("터미널 붙여넣기")
    paste_sw = Switch(
        "붙여넣은 글 앞뒤에 200~, ~가 생기지 않게 하기",
        tooltip="~/.inputrc에 설정을 추가합니다. 새로 여는 터미널부터 적용됩니다.",
    )
    paste_sec.add_row(paste_sw)

    # Section 2: Core Cinnamon system shortcuts editor
    sys_sec = page.add_section("주요 시스템 단축키 편집")
    sys_controls: list[tuple[shortcuts.SystemShortcutSpec, ShortcutCaptureButton]] = []

    for spec in shortcuts.SYSTEM_SHORTCUTS:
        row = ActionRow(spec.label, spec.description)
        cap = ShortcutCaptureButton()
        reset_btn = Gtk.Button(label="기본값")
        reset_btn.set_tooltip_text(f"'{spec.label}' 단축키를 Linux Mint 초기 기본값으로 되돌립니다.")
        row.add_action(cap)
        row.add_action(reset_btn)
        sys_sec.add_row(row)
        sys_controls.append((spec, cap))

        def _bind_sys(
            s: shortcuts.SystemShortcutSpec = spec,
            c: ShortcutCaptureButton = cap,
            r: Gtk.Button = reset_btn,
        ) -> None:
            def _on_changed(new_accel: str) -> None:
                if syncing["flag"]:
                    return
                ok, msg = shortcuts.set_primary_system_shortcut(s, new_accel)
                log.log_line(f"{'[완료]' if ok else '[오류]'} {s.label}: {msg}")
                refresh_all()

            def _on_reset(*_args) -> None:
                ok, msg = shortcuts.reset_binding(s.schema, s.gsettings_key)
                log.log_line(f"{'[완료]' if ok else '[오류]'} {s.label}: {msg}")
                refresh_all()

            c._on_changed = _on_changed
            r.connect("clicked", _on_reset)

        _bind_sys()

    # Section 3: Custom app/command shortcuts manager
    custom_sec = page.add_section("사용자 지정 앱·명령 단축키")

    # Columns: binding_id, name, shortcut_label, command
    store = Gtk.ListStore(str, str, str, str)
    tree = Gtk.TreeView(model=store)
    tree.set_headers_visible(True)
    tree.set_rules_hint(True)

    for idx, (col_title, expand) in enumerate(
        [("이름", False), ("단축키", False), ("실행 명령", True)],
        start=1,
    ):
        renderer = Gtk.CellRendererText()
        if expand:
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
        col = Gtk.TreeViewColumn(col_title, renderer, text=idx)
        col.set_resizable(True)
        col.set_expand(expand)
        tree.append_column(col)

    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    scroller.set_min_content_height(125)
    scroller.set_shadow_type(Gtk.ShadowType.IN)
    scroller.add(tree)

    tree_row = SettingsWidget()
    tree_row.pack_start(scroller, True, True, 0)
    custom_sec.add_row(tree_row)

    name_row = SettingsWidget()
    name_lbl = Gtk.Label(label="단축키 이름")
    name_lbl.set_xalign(0.0)
    name_entry = Gtk.Entry()
    name_entry.set_placeholder_text("예: 한국어 애드온 열기 / Tabby 터미널")
    name_entry.set_hexpand(True)
    name_row.pack_start(name_lbl, False, False, 0)
    name_row.pack_end(name_entry, True, True, 0)
    custom_sec.add_row(name_row)

    cmd_row = SettingsWidget()
    cmd_lbl = Gtk.Label(label="실행 명령")
    cmd_lbl.set_xalign(0.0)
    cmd_entry = Gtk.Entry()
    cmd_entry.set_placeholder_text("예: cinnamon-settings cinammon_addon 또는 tabby")
    cmd_entry.set_hexpand(True)
    browse_btn = Gtk.Button(label="찾아보기")
    browse_btn.set_tooltip_text("실행할 프로그램이나 스크립트 파일을 파일 선택 창에서 고릅니다.")
    cmd_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    cmd_box.pack_start(cmd_entry, True, True, 0)
    cmd_box.pack_start(browse_btn, False, False, 0)
    cmd_row.pack_start(cmd_lbl, False, False, 0)
    cmd_row.pack_end(cmd_box, True, True, 0)
    custom_sec.add_row(cmd_row)

    key_row = SettingsWidget()
    key_lbl = Gtk.Label(label="단축키 지정")
    key_lbl.set_xalign(0.0)
    custom_capture = ShortcutCaptureButton()
    key_row.pack_start(key_lbl, False, False, 0)
    key_row.pack_end(custom_capture, False, False, 0)
    custom_sec.add_row(key_row)

    custom_actions = ActionRow("사용자 단축키 관리", "Cinnamon 전역 단축키에 즉시 등록·수정·삭제됩니다.")
    new_btn = Gtk.Button(label="새로 입력")
    new_btn.set_tooltip_text("입력 칸을 비워 새 사용자 단축키를 작성합니다.")
    save_btn = Gtk.Button(label="저장 및 적용")
    save_btn.set_tooltip_text("입력한 이름·명령·단축키를 Cinnamon 전역 단축키에 즉시 저장합니다.")
    save_btn.get_style_context().add_class("suggested-action")
    delete_btn = Gtk.Button(label="삭제")
    delete_btn.set_tooltip_text("목록에서 선택한 사용자 단축키를 제거합니다.")
    delete_btn.get_style_context().add_class("destructive-action")
    custom_actions.add_action(new_btn)
    custom_actions.add_action(save_btn)
    custom_actions.add_action(delete_btn)
    custom_sec.add_row(custom_actions)

    page.pack_start(log, False, True, 0)

    syncing = {"flag": False}
    state: dict[str, object] = {
        "selected_id": None,
        "by_id": {},
    }

    def refresh_custom_list(select_id: Optional[str] = None) -> None:
        store.clear()
        items = shortcuts.list_user_custom_shortcuts()
        by_id = {b.binding_id: b for b in items}
        state["by_id"] = by_id

        target_iter = None
        for b in items:
            accel_label = format_accel_label(b.bindings[0]) if b.bindings else "미지정"
            it = store.append([b.binding_id, b.name, accel_label, b.command])
            if select_id and b.binding_id == select_id:
                target_iter = it

        if target_iter is not None:
            tree.get_selection().select_iter(target_iter)
        else:
            delete_btn.set_sensitive(state["selected_id"] in by_id)

    def refresh_all(*_args) -> None:
        syncing["flag"] = True
        try:
            for preset, sw in preset_switches:
                sw.content_widget.set_active(shortcuts.is_windows_preset_enabled(preset))

            tm_st = taskmgr.get_status()
            taskmgr_sw.content_widget.set_active(tm_st.shortcut_enabled)
            paste_sw.content_widget.set_active(terminal_paste.is_enabled())

            for spec, cap in sys_controls:
                cur = shortcuts.get_binding_list(spec.schema, spec.gsettings_key)
                cap.set_accel(cur[0] if cur else "", notify=False)

            refresh_custom_list(select_id=state["selected_id"])  # type: ignore[arg-type]
        finally:
            syncing["flag"] = False

    def on_preset_toggled(preset: shortcuts.WindowsPresetSpec, sw: Switch) -> None:
        if syncing["flag"]:
            return
        ok, msg = shortcuts.set_windows_preset(preset, sw.content_widget.get_active())
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_all()

    def on_taskmgr_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        if taskmgr_sw.content_widget.get_active():
            ok, msg = taskmgr.enable_taskmgr_shortcut()
        else:
            ok, msg = taskmgr.disable_taskmgr_shortcut()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_all()

    def on_paste_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = terminal_paste.set_enabled(paste_sw.content_widget.get_active())
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_all()

    def on_apply_all_win(*_args) -> None:
        ok, logs = shortcuts.apply_all_windows_presets()
        for line in logs:
            log.log_line(f"{'[완료]' if ok else '[안내]'} {line}")
        refresh_all()

    def on_selection_changed(selection: Gtk.TreeSelection) -> None:
        model, it = selection.get_selected()
        if it is None:
            delete_btn.set_sensitive(False)
            return
        bid = model.get_value(it, 0)
        item: Optional[keybindings.CustomBinding] = state["by_id"].get(bid)  # type: ignore[union-attr]
        if item is None:
            return
        state["selected_id"] = bid
        name_entry.set_text(item.name)
        cmd_entry.set_text(item.command)
        custom_capture.set_accel(item.bindings[0] if item.bindings else "", notify=False)
        delete_btn.set_sensitive(True)

    def on_new_custom(*_args) -> None:
        state["selected_id"] = None
        tree.get_selection().unselect_all()
        name_entry.set_text("")
        cmd_entry.set_text("")
        custom_capture.set_accel("", notify=False)
        delete_btn.set_sensitive(False)
        name_entry.grab_focus()

    def on_browse_cmd(*_args) -> None:
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        dialog = Gtk.FileChooserDialog(
            title="실행할 프로그램 선택",
            transient_for=parent,
            action=Gtk.FileChooserAction.OPEN,
            buttons=("취소", Gtk.ResponseType.CANCEL, "선택", Gtk.ResponseType.ACCEPT),
        )
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            chosen = dialog.get_filename()
            if chosen:
                cmd_entry.set_text(chosen)
                if not name_entry.get_text().strip():
                    name_entry.set_text(Path(chosen).stem)
        dialog.destroy()

    def on_save_custom(*_args) -> None:
        ok, msg, new_id = shortcuts.save_user_custom_shortcut(
            name=name_entry.get_text(),
            command=cmd_entry.get_text(),
            accel=custom_capture.get_accel(),
            binding_id=state["selected_id"],  # type: ignore[arg-type]
        )
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        if ok:
            state["selected_id"] = new_id
            refresh_custom_list(select_id=new_id)

    def on_delete_custom(*_args) -> None:
        bid = state["selected_id"]
        if not isinstance(bid, str):
            return
        ok, msg = shortcuts.delete_user_custom_shortcut(bid)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        on_new_custom()
        refresh_custom_list()

    for preset, sw in preset_switches:
        sw.content_widget.connect("notify::active", lambda *_a, p=preset, s=sw: on_preset_toggled(p, s))

    taskmgr_sw.content_widget.connect("notify::active", on_taskmgr_toggled)
    paste_sw.content_widget.connect("notify::active", on_paste_toggled)
    apply_all_win_btn.connect("clicked", on_apply_all_win)
    refresh_btn.connect("clicked", refresh_all)
    tree.get_selection().connect("changed", on_selection_changed)
    new_btn.connect("clicked", on_new_custom)
    browse_btn.connect("clicked", on_browse_cmd)
    save_btn.connect("clicked", on_save_custom)
    delete_btn.connect("clicked", on_delete_custom)

    refresh_all()
    return page
