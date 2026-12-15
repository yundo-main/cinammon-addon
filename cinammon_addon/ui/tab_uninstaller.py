#!/usr/bin/env python3
"""Tab 9: Safe program uninstaller for APT (.deb), Flatpak, and local user apps."""

from __future__ import annotations

import threading
from typing import Optional

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, Pango
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget

from .. import uninstaller
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow

_SOURCE_LABELS = {
    "apt": "APT (.deb)",
    "flatpak": "Flatpak",
    "local": "로컬 앱",
}


def build_uninstaller_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "APT(.deb), Flatpak, 로컬 앱을 한 곳에서 검색하고 안전하게 삭제합니다.",
            "• 안전 보호: Cinnamon·커널·systemd 등 핵심 OS 패키지는 실수 방지를 위해 목록에서 자동 제외됩니다.\n"
            "• 삭제(Remove): 프로그램만 제거하고 설정 파일은 보존합니다.\n"
            "• 완전 삭제(Purge, APT 전용): 프로그램과 시스템 설정 파일까지 모두 제거합니다.\n"
            "• 미사용 패키지 정리(autoremove): 다른 앱을 지우고 남은 불필요한 의존성 패키지를 정리합니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("프로그램 삭제 작업 로그", height=130)

    # Section 1: Search & Filter + Installed Programs List
    list_sec = page.add_section("설치된 프로그램 목록 (안전 보호 적용)")

    summary_row = StatusRow("감지된 삭제 가능 프로그램", "불러오는 중...")
    list_sec.add_row(summary_row)

    filter_row = SettingsWidget()
    search_entry = Gtk.SearchEntry()
    search_entry.set_placeholder_text("프로그램 이름 또는 패키지명 검색...")
    search_entry.set_hexpand(True)

    source_combo = Gtk.ComboBoxText()
    source_combo.append("all", "전체 유형")
    source_combo.append("apt", "APT (.deb)")
    source_combo.append("flatpak", "Flatpak")
    source_combo.append("local", "로컬 앱")
    source_combo.set_active_id("all")

    refresh_btn = Gtk.Button(label="목록 새로고침")

    filter_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    filter_box.pack_start(search_entry, True, True, 0)
    filter_box.pack_start(source_combo, False, False, 0)
    filter_box.pack_start(refresh_btn, False, False, 0)
    filter_row.pack_start(filter_box, True, True, 0)
    list_sec.add_row(filter_row)

    # Columns: index_key, source_label, name, identifier, version
    store = Gtk.ListStore(str, str, str, str, str)
    tree = Gtk.TreeView(model=store)
    tree.set_headers_visible(True)
    tree.set_rules_hint(True)

    for idx, (title, expand) in enumerate(
        [("유형", False), ("프로그램 이름", True), ("패키지 / ID", True), ("버전", False)],
        start=1,
    ):
        renderer = Gtk.CellRendererText()
        if expand:
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
        col = Gtk.TreeViewColumn(title, renderer, text=idx)
        col.set_resizable(True)
        col.set_expand(expand)
        tree.append_column(col)

    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    scroller.set_min_content_height(210)
    scroller.set_shadow_type(Gtk.ShadowType.IN)
    scroller.add(tree)

    tree_row = SettingsWidget()
    tree_row.pack_start(scroller, True, True, 0)
    list_sec.add_row(tree_row)

    # Section 2: Uninstall Actions
    action_sec = page.add_section("선택 프로그램 삭제 및 정리")

    del_row = ActionRow(
        "프로그램 삭제",
        "핵심 OS/Cinnamon 패키지는 실수 방지를 위해 목록에서 자동 제외되며, 삭제 전 확인 창이 표시됩니다.",
    )
    remove_btn = Gtk.Button(label="삭제")
    remove_btn.set_tooltip_text("선택한 프로그램을 제거합니다. (삭제 전 확인 창 표시)")
    remove_btn.get_style_context().add_class("destructive-action")
    purge_btn = Gtk.Button(label="설정까지 완전 삭제 (Purge)")
    purge_btn.set_tooltip_text("APT 패키지와 시스템 설정 파일까지 완전히 삭제합니다.")
    purge_btn.get_style_context().add_class("destructive-action")
    autoremove_btn = Gtk.Button(label="미사용 패키지 정리")
    autoremove_btn.set_tooltip_text("apt-get autoremove를 실행해 더 이상 필요 없는 의존성 패키지를 정리합니다.")

    del_row.add_action(remove_btn)
    del_row.add_action(purge_btn)
    del_row.add_action(autoremove_btn)
    action_sec.add_row(del_row)

    page.pack_start(log, False, True, 0)

    busy_widgets = [remove_btn, purge_btn, autoremove_btn, refresh_btn]

    state: dict[str, object] = {
        "all_programs": [],
        "by_key": {},
    }

    def _program_key(prog: uninstaller.InstalledProgram) -> str:
        return f"{prog.source}:{prog.identifier}"

    def get_selected_program() -> Optional[uninstaller.InstalledProgram]:
        model, it = tree.get_selection().get_selected()
        if it is None:
            return None
        key = model.get_value(it, 0)
        return state["by_key"].get(key)  # type: ignore[union-attr]

    def update_action_buttons(*_args) -> None:
        prog = get_selected_program()
        remove_btn.set_sensitive(prog is not None and not log.busy)
        purge_btn.set_sensitive(prog is not None and prog.source == "apt" and not log.busy)

    def apply_filter(*_args) -> None:
        query = search_entry.get_text().strip().lower()
        src_filter = source_combo.get_active_id() or "all"
        programs: list[uninstaller.InstalledProgram] = state["all_programs"]  # type: ignore[assignment]

        store.clear()
        shown = 0
        for p in programs:
            if src_filter != "all" and p.source != src_filter:
                continue
            if query and query not in p.name.lower() and query not in p.identifier.lower():
                continue
            store.append(
                [
                    _program_key(p),
                    _SOURCE_LABELS.get(p.source, p.source),
                    p.name,
                    p.identifier,
                    p.version,
                ]
            )
            shown += 1

        summary_row.set_value(f"총 {len(programs)}개 중 {shown}개 표시")
        update_action_buttons()

    def reload_programs(*_args) -> None:
        summary_row.set_value("설치된 프로그램 스캔 중...")
        refresh_btn.set_sensitive(False)

        def _worker() -> None:
            items = uninstaller.list_all_programs()

            def _done() -> bool:
                state["all_programs"] = items
                state["by_key"] = {_program_key(p): p for p in items}
                refresh_btn.set_sensitive(True)
                apply_filter()
                return False

            GLib.idle_add(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def confirm_uninstall(prog: uninstaller.InstalledProgram, purge: bool) -> bool:
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        mode_text = "설정 파일까지 완전 삭제(purge)" if purge else "삭제"
        dialog = Gtk.MessageDialog(
            transient_for=parent,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE,
            text=f"'{prog.name}'을(를) {mode_text}할까요?",
        )
        dialog.format_secondary_text(
            f"유형: {_SOURCE_LABELS.get(prog.source, prog.source)}\n"
            f"패키지 / ID: {prog.identifier}\n\n"
            "삭제 후에는 필요한 경우 다시 설치해야 합니다."
        )
        dialog.add_button("취소", Gtk.ResponseType.CANCEL)
        confirm_btn = dialog.add_button(mode_text, Gtk.ResponseType.ACCEPT)
        confirm_btn.get_style_context().add_class("destructive-action")
        resp = dialog.run()
        dialog.destroy()
        return resp == Gtk.ResponseType.ACCEPT

    def run_uninstall(purge: bool) -> None:
        prog = get_selected_program()
        if prog is None:
            return
        if not confirm_uninstall(prog, purge=purge):
            return

        if prog.source == "local":
            ok, msg = uninstaller.remove_local_program(prog)
            log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
            reload_programs()
            return

        if prog.source == "flatpak":
            cmd = uninstaller.build_remove_flatpak_cmd(prog.identifier)
            log.run_command(
                cmd,
                task_name=f"{prog.name} (Flatpak) 삭제",
                on_complete=lambda _rc: reload_programs(),
                disable_widgets=busy_widgets,
            )
            return

        if prog.source == "apt":
            try:
                cmd = uninstaller.build_remove_apt_cmd(prog.identifier, purge=purge)
            except ValueError as exc:
                log.log_line(f"[오류] {exc}")
                return
            log.run_command(
                cmd,
                task_name=f"{prog.name} ({prog.identifier}) {'완전 삭제' if purge else '삭제'}",
                on_complete=lambda _rc: reload_programs(),
                disable_widgets=busy_widgets,
            )

    search_entry.connect("search-changed", apply_filter)
    source_combo.connect("changed", apply_filter)
    refresh_btn.connect("clicked", reload_programs)
    tree.get_selection().connect("changed", update_action_buttons)
    remove_btn.connect("clicked", lambda *_: run_uninstall(purge=False))
    purge_btn.connect("clicked", lambda *_: run_uninstall(purge=True))
    autoremove_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            uninstaller.build_autoremove_apt_cmd(),
            task_name="미사용 APT 패키지 정리",
            on_complete=lambda _rc: reload_programs(),
            disable_widgets=busy_widgets,
        ),
    )

    update_action_buttons()
    reload_programs()
    return page
