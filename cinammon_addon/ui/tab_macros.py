#!/usr/bin/env python3
"""Tab 6: Macro key editor with Cinnamon global shortcut sync and xdotool/xclip runner."""

from __future__ import annotations

import threading
from typing import Optional

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, Pango
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import macros
from .widgets import ActionRow, HelpBanner, LogConsole, ShortcutCaptureButton, StatusRow, format_accel_label

_TYPE_LABELS = {
    "text": "텍스트 입력",
    "keys": "키 시퀀스",
    "repeat": "토글 반복",
    "command": "명령 실행",
}

_PAYLOAD_HINTS = {
    "text": "입력할 텍스트를 그대로 작성하세요. 여러 줄과 한글 모두 클립보드 붙여넣기로 정확하게 입력됩니다.",
    "keys": "줄바꿈 또는 쉼표(,)로 키 조합을 순서대로 적으세요. 예: ctrl+a, delay:100, ctrl+c, alt+Tab, ctrl+v",
    "repeat": "단축키를 한 번 누르면 이 키를 계속 반복 입력하고, 같은 단축키를 다시 누르면 정지합니다. 예: BackSpace (최대 2분 자동 안전정지)",
    "command": "실행할 셸 명령어 또는 앱 경로를 입력하세요. 예: nemo ~/Downloads",
}


def build_macros_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "단축키 한 번으로 상용구(한글 포함), 연속 키 입력, 토글 자동 반복 삭제(백스페이스 등), 명령어를 실행합니다.",
            "• 먼저 상단의 'xdotool / xclip 설치'를 완료해야 텍스트 입력·키 시퀀스·토글 반복이 동작합니다.\n"
            "• 백스페이스 토글 반복: '백스페이스 토글 추가' 버튼으로 Win+BackSpace 프리셋을 바로 등록할 수 있습니다. 한 번 누르면 계속 지워지고, 다시 누르면 정지합니다.\n"
            "• 주의: 토글 반복 단축키에는 단독 BackSpace나 Ctrl+Alt+BackSpace(X11 재시작 키)를 지정하지 마세요.\n"
            "• 텍스트 붙여넣기: 클립보드를 이용해 한글·멀티라인 문구를 정확히 입력하고 기존 클립보드를 복원합니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("매크로 편집·실행 로그", height=120)

    # Section 1: Tool dependencies (xdotool + xclip)
    tool_sec = page.add_section("매크로 실행 도구 (xdotool / xclip)")
    tool_status_row = StatusRow("도구 설치 상태")
    tool_sec.add_row(tool_status_row)

    tool_action_row = ActionRow(
        "필수 패키지 설치",
        "텍스트 붙여넣기(한글 지원)와 키 조합 시퀀스 실행을 위해 xdotool 및 xclip이 필요합니다.",
    )
    install_tools_btn = Gtk.Button(label="xdotool / xclip 설치")
    install_tools_btn.set_tooltip_text("관리자 권한(pkexec)으로 매크로 키 전송(xdotool)과 한글 클립보드(xclip) 도구를 설치합니다.")
    tool_action_row.add_action(install_tools_btn)
    tool_sec.add_row(tool_action_row)

    # Section 2: Macro List
    list_sec = page.add_section("등록된 매크로 목록")

    # Columns: macro_id, enabled_str, name, shortcut_label, type_label, preview
    store = Gtk.ListStore(str, str, str, str, str, str)
    tree = Gtk.TreeView(model=store)
    tree.set_headers_visible(True)
    tree.set_rules_hint(True)

    for idx, (col_title, expand, max_chars) in enumerate(
        [
            ("상태", False, 6),
            ("이름", True, 20),
            ("단축키", False, 20),
            ("유형", False, 12),
            ("내용 미리보기", True, 30),
        ],
        start=1,
    ):
        renderer = Gtk.CellRendererText()
        if expand:
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
        col = Gtk.TreeViewColumn(col_title, renderer, text=idx)
        col.set_resizable(True)
        col.set_expand(expand)
        tree.append_column(col)

    tree_scroller = Gtk.ScrolledWindow()
    tree_scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    tree_scroller.set_min_content_height(145)
    tree_scroller.set_shadow_type(Gtk.ShadowType.IN)
    tree_scroller.add(tree)

    tree_holder = SettingsWidget()
    tree_holder.pack_start(tree_scroller, True, True, 0)
    list_sec.add_row(tree_holder)

    list_actions = ActionRow("목록 관리", "매크로를 추가·삭제하거나 백스페이스 토글 프리셋 추가, 반복 정지, 단축키 동기화를 수행합니다.")
    add_btn = Gtk.Button(label="새 매크로")
    add_btn.set_tooltip_text("목록에 새 매크로 항목을 추가합니다.")
    add_btn.get_style_context().add_class("suggested-action")
    bs_preset_btn = Gtk.Button(label="백스페이스 토글 추가")
    bs_preset_btn.set_tooltip_text("Win+BackSpace로 백스페이스 연속 삭제를 켜고 끄는 토글 매크로를 바로 추가합니다.")
    stop_repeat_btn = Gtk.Button(label="반복 정지")
    stop_repeat_btn.set_tooltip_text("현재 실행 중인 모든 토글 반복 매크로를 즉시 정지합니다.")
    delete_btn = Gtk.Button(label="삭제")
    delete_btn.set_tooltip_text("선택한 매크로를 목록과 Cinnamon 단축키에서 모두 제거합니다.")
    delete_btn.get_style_context().add_class("destructive-action")
    test_btn = Gtk.Button(label="테스트 실행")
    test_btn.set_tooltip_text("현재 편집 중인 매크로 동작을 즉시 시험 실행(토글 반복은 시작/정지)합니다.")
    sync_btn = Gtk.Button(label="단축키 동기화")
    sync_btn.set_tooltip_text("저장된 모든 활성 매크로를 Cinnamon 전역 단축키에 다시 등록합니다.")
    list_actions.add_action(add_btn)
    list_actions.add_action(bs_preset_btn)
    list_actions.add_action(stop_repeat_btn)
    list_actions.add_action(delete_btn)
    list_actions.add_action(test_btn)
    list_actions.add_action(sync_btn)
    list_sec.add_row(list_actions)

    # Section 3: Macro Editor
    edit_sec = page.add_section("매크로 편집기")

    enabled_switch = Switch("매크로 활성화", tooltip="비활성화하면 Cinnamon 전역 단축키에서 제외됩니다.")
    enabled_switch.content_widget.set_active(True)
    edit_sec.add_row(enabled_switch)

    name_row = SettingsWidget()
    name_label = Gtk.Label(label="매크로 이름")
    name_label.set_xalign(0.0)
    name_entry = Gtk.Entry()
    name_entry.set_placeholder_text("예: 이메일 서명 입력 / 창 전환 복사")
    name_entry.set_hexpand(True)
    name_row.pack_start(name_label, False, False, 0)
    name_row.pack_end(name_entry, True, True, 0)
    edit_sec.add_row(name_row)

    shortcut_row = SettingsWidget()
    shortcut_label = Gtk.Label(label="호출 단축키")
    shortcut_label.set_xalign(0.0)
    shortcut_capture = ShortcutCaptureButton()
    shortcut_row.pack_start(shortcut_label, False, False, 0)
    shortcut_row.pack_end(shortcut_capture, False, False, 0)
    edit_sec.add_row(shortcut_row)

    type_row = SettingsWidget()
    type_label = Gtk.Label(label="동작 유형")
    type_label.set_xalign(0.0)
    type_combo = Gtk.ComboBoxText()
    for code, label in macros.ACTION_TYPES:
        type_combo.append(code, label)
    type_combo.set_active_id("text")
    type_row.pack_start(type_label, False, False, 0)
    type_row.pack_end(type_combo, False, False, 0)
    edit_sec.add_row(type_row)

    delay_row = SettingsWidget()
    delay_label = Gtk.Label(label="실행 전 대기 시간 (ms)")
    delay_label.set_xalign(0.0)
    delay_spin = Gtk.SpinButton.new_with_range(0, 5000, 10)
    delay_spin.set_value(80)
    delay_spin.set_tooltip_text("단축키에서 손을 떼는 순간 키 충돌을 막기 위한 짧은 대기 시간입니다.")
    delay_row.pack_start(delay_label, False, False, 0)
    delay_row.pack_end(delay_spin, False, False, 0)
    edit_sec.add_row(delay_row)

    payload_hint = Gtk.Label(label=_PAYLOAD_HINTS["text"])
    payload_hint.set_xalign(0.0)
    payload_hint.set_line_wrap(True)
    payload_hint.get_style_context().add_class("dim-label")

    payload_buffer = Gtk.TextBuffer()
    payload_view = Gtk.TextView(buffer=payload_buffer)
    payload_view.set_monospace(True)
    payload_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    payload_view.set_left_margin(6)
    payload_view.set_right_margin(6)
    payload_view.set_top_margin(4)
    payload_view.set_bottom_margin(4)

    payload_scroller = Gtk.ScrolledWindow()
    payload_scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    payload_scroller.set_min_content_height(90)
    payload_scroller.set_shadow_type(Gtk.ShadowType.IN)
    payload_scroller.add(payload_view)

    payload_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    payload_box.pack_start(payload_hint, False, False, 0)
    payload_box.pack_start(payload_scroller, True, True, 0)

    payload_row = SettingsWidget()
    payload_row.pack_start(payload_box, True, True, 0)
    edit_sec.add_row(payload_row)

    save_row = ActionRow(
        "변경 사항 저장",
        "~/.config/cinammon-addon/macros.json에 저장하고 Cinnamon 단축키에 즉시 반영합니다.",
    )
    save_btn = Gtk.Button(label="저장 및 단축키 적용")
    save_btn.set_tooltip_text("편집한 매크로를 macros.json에 저장하고 Cinnamon 전역 단축키에 즉시 반영합니다.")
    save_btn.get_style_context().add_class("suggested-action")
    save_row.add_action(save_btn)
    edit_sec.add_row(save_row)

    page.pack_start(log, False, True, 0)

    # In-memory state
    state: dict[str, object] = {
        "macros": macros.load_macros(),
        "selected_id": None,
    }

    def get_macros_list() -> list[macros.MacroEntry]:
        return state["macros"]  # type: ignore[return-value]

    def get_selected_macro() -> Optional[macros.MacroEntry]:
        sel_id = state["selected_id"]
        for m in get_macros_list():
            if m.macro_id == sel_id:
                return m
        return None

    def set_editor_sensitive(enabled: bool) -> None:
        for w in (
            enabled_switch,
            name_entry,
            shortcut_capture,
            type_combo,
            delay_spin,
            payload_view,
            save_btn,
            delete_btn,
            test_btn,
        ):
            w.set_sensitive(enabled)

    def _update_delay_ui(action_type: str) -> None:
        if action_type == "repeat":
            delay_label.set_text("반복 간격 (ms)")
            delay_spin.set_tooltip_text("토글 반복 시 키를 다시 누르는 간격입니다 (기본 60ms, 작을수록 빠르게 지워짐, 최소 30ms).")
        else:
            delay_label.set_text("실행 전 대기 시간 (ms)")
            delay_spin.set_tooltip_text("단축키에서 손을 떼는 순간 키 충돌을 막기 위한 짧은 대기 시간입니다.")

    def populate_editor(entry: Optional[macros.MacroEntry]) -> None:
        if entry is None:
            set_editor_sensitive(False)
            name_entry.set_text("")
            shortcut_capture.set_accel("")
            type_combo.set_active_id("text")
            delay_spin.set_value(80)
            payload_buffer.set_text("")
            _update_delay_ui("text")
            return

        set_editor_sensitive(True)
        enabled_switch.content_widget.set_active(entry.enabled)
        name_entry.set_text(entry.name)
        shortcut_capture.set_accel(entry.shortcut)
        type_combo.set_active_id(entry.action_type)
        delay_spin.set_value(entry.delay_ms)
        payload_buffer.set_text(entry.payload)
        payload_hint.set_text(_PAYLOAD_HINTS.get(entry.action_type, ""))
        _update_delay_ui(entry.action_type)

    def refresh_tools() -> None:
        ts = macros.get_tool_status()
        if ts.xdotool_installed and ts.xclip_installed:
            tool_status_row.set_value("<span foreground='#2ec27e'><b>xdotool, xclip 모두 설치됨</b></span>", markup=True)
            install_tools_btn.set_label("도구 재설치")
        else:
            missing = []
            if not ts.xdotool_installed:
                missing.append("xdotool")
            if not ts.xclip_installed:
                missing.append("xclip")
            tool_status_row.set_value(
                f"<span foreground='#e5a50a'>미설치 ({', '.join(missing)})</span>",
                markup=True,
            )
            install_tools_btn.set_label("xdotool / xclip 설치")

    def refresh_tree(select_id: Optional[str] = None) -> None:
        store.clear()
        items = get_macros_list()
        target_id = select_id if select_id is not None else state["selected_id"]
        target_iter = None

        for m in items:
            preview = m.payload.replace("\n", " ↵ ").strip()
            if len(preview) > 40:
                preview = preview[:39] + "…"
            it = store.append(
                [
                    m.macro_id,
                    "ON" if m.enabled else "OFF",
                    m.name,
                    format_accel_label(m.shortcut) if m.shortcut else "미지정",
                    _TYPE_LABELS.get(m.action_type, m.action_type),
                    preview or "(비어 있음)",
                ]
            )
            if m.macro_id == target_id:
                target_iter = it

        if target_iter is None and len(store) > 0:
            target_iter = store.get_iter_first()

        selection = tree.get_selection()
        if target_iter is not None:
            selection.select_iter(target_iter)
            state["selected_id"] = store.get_value(target_iter, 0)
            populate_editor(get_selected_macro())
        else:
            state["selected_id"] = None
            populate_editor(None)

    def on_selection_changed(selection: Gtk.TreeSelection) -> None:
        model, it = selection.get_selected()
        if it is None:
            state["selected_id"] = None
            populate_editor(None)
            return
        state["selected_id"] = model.get_value(it, 0)
        populate_editor(get_selected_macro())

    def on_type_changed(*_args) -> None:
        code = type_combo.get_active_id() or "text"
        payload_hint.set_text(_PAYLOAD_HINTS.get(code, ""))
        _update_delay_ui(code)

    def on_add_backspace_preset(*_args) -> None:
        preset = macros.create_backspace_toggle_preset()
        get_macros_list().append(preset)
        macros.save_macros(get_macros_list())
        ok, msg = macros.sync_macros_to_cinnamon(get_macros_list())
        refresh_tree(select_id=preset.macro_id)
        log.log_line(
            f"{'[완료]' if ok else '[오류]'} '{preset.name}' 추가 완료 (단축키: Win+BackSpace, 간격 60ms) — {msg}"
        )
        if not macros.get_tool_status().xdotool_installed:
            log.log_line("[안내] 동작하려면 상단의 'xdotool / xclip 설치' 버튼을 먼저 눌러 설치해 주세요.")

    def on_stop_all_repeats(*_args) -> None:
        count = macros.stop_all_repeat_macros()
        if count > 0:
            log.log_line(f"[완료] 실행 중인 반복 매크로 {count}개를 정지했습니다.")
        else:
            log.log_line("[안내] 현재 실행 중인 반복 매크로가 없습니다.")

    def on_add_macro(*_args) -> None:
        new_entry = macros.MacroEntry(
            macro_id=macros.new_macro_id(),
            name=f"새 매크로 {len(get_macros_list()) + 1}",
            shortcut="",
            action_type="text",
            payload="",
            delay_ms=80,
            enabled=True,
        )
        get_macros_list().append(new_entry)
        macros.save_macros(get_macros_list())
        refresh_tree(select_id=new_entry.macro_id)
        name_entry.grab_focus()
        log.log_line(f"[안내] 새 매크로를 추가했습니다: {new_entry.name} (편집 후 '저장 및 단축키 적용' 클릭)")

    def on_save_macro(*_args) -> None:
        entry = get_selected_macro()
        if entry is None:
            return
        start, end = payload_buffer.get_bounds()
        entry.enabled = enabled_switch.content_widget.get_active()
        entry.name = name_entry.get_text().strip() or "이름 없는 매크로"
        entry.shortcut = shortcut_capture.get_accel()
        entry.action_type = type_combo.get_active_id() or "text"
        entry.delay_ms = int(delay_spin.get_value())
        entry.payload = payload_buffer.get_text(start, end, True)

        if entry.action_type == "repeat":
            sc_low = entry.shortcut.strip().lower()
            if sc_low == "backspace":
                log.log_line("[주의] 단독 BackSpace를 단축키로 지정하면 일반 지우기 키와 충돌합니다. Win+BackSpace 같은 조합키를 권장합니다.")
            elif "control" in sc_low and "alt" in sc_low and "backspace" in sc_low:
                log.log_line("[주의] Ctrl+Alt+BackSpace는 X11 화면 재시작 단축키와 충돌할 수 있습니다. 다른 조합키를 권장합니다.")

        macros.save_macros(get_macros_list())
        ok, msg = macros.sync_macros_to_cinnamon(get_macros_list())
        log.log_line(f"{'[완료]' if ok else '[오류]'} '{entry.name}' 저장 — {msg}")
        refresh_tree(select_id=entry.macro_id)

    def on_delete_macro(*_args) -> None:
        entry = get_selected_macro()
        if entry is None:
            return
        macros.stop_repeat_macro(entry.macro_id)
        items = [m for m in get_macros_list() if m.macro_id != entry.macro_id]
        state["macros"] = items
        macros.save_macros(items)
        ok, msg = macros.sync_macros_to_cinnamon(items)
        log.log_line(f"{'[완료]' if ok else '[오류]'} '{entry.name}' 삭제 — {msg}")
        refresh_tree(select_id=None)

    def on_sync_all(*_args) -> None:
        macros.save_macros(get_macros_list())
        ok, msg = macros.sync_macros_to_cinnamon(get_macros_list())
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def on_test_macro(*_args) -> None:
        entry = get_selected_macro()
        if entry is None:
            return
        start, end = payload_buffer.get_bounds()
        preview_entry = macros.MacroEntry(
            macro_id=entry.macro_id,
            name=name_entry.get_text().strip() or entry.name,
            shortcut=shortcut_capture.get_accel(),
            action_type=type_combo.get_active_id() or "text",
            payload=payload_buffer.get_text(start, end, True),
            delay_ms=int(delay_spin.get_value()),
            enabled=True,
        )
        if preview_entry.action_type == "repeat":
            # Persist current values so the detached repeat worker reads the latest payload/interval.
            entry.name = preview_entry.name
            entry.shortcut = preview_entry.shortcut
            entry.action_type = "repeat"
            entry.payload = preview_entry.payload
            entry.delay_ms = preview_entry.delay_ms
            entry.enabled = True
            macros.save_macros(get_macros_list())
        log.log_line(f"[실행] 테스트 실행: {preview_entry.name}...")

        def _worker() -> None:
            ok, msg = macros.execute_macro(preview_entry)
            GLib.idle_add(log.log_line, f"{'[완료]' if ok else '[오류]'} {msg}")

        threading.Thread(target=_worker, daemon=True).start()

    tree.get_selection().connect("changed", on_selection_changed)
    type_combo.connect("changed", on_type_changed)
    add_btn.connect("clicked", on_add_macro)
    bs_preset_btn.connect("clicked", on_add_backspace_preset)
    stop_repeat_btn.connect("clicked", on_stop_all_repeats)
    save_btn.connect("clicked", on_save_macro)
    delete_btn.connect("clicked", on_delete_macro)
    sync_btn.connect("clicked", on_sync_all)
    test_btn.connect("clicked", on_test_macro)
    install_tools_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            macros.build_install_macro_tools_cmd(),
            task_name="xdotool 및 xclip 설치",
            on_complete=lambda _rc: refresh_tools(),
            disable_widgets=[install_tools_btn],
        ),
    )

    refresh_tools()
    refresh_tree()
    return page
