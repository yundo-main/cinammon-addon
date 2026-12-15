#!/usr/bin/env python3
"""Tab 8: Desktop icon (.desktop shortcut) creator and manager."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import desktop_icons
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_desktop_icons_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "바탕화면(~/바탕화면)에 앱·웹앱·폴더 바로가기 아이콘을 만들고 관리합니다.",
            "• 빠른 생성: 자주 쓰는 앱 버튼이나 '설치된 앱에서 추가' 목록으로 클릭 한 번에 바로가기를 만듭니다.\n"
            "• 웹사이트(URL) 유형에서 '웹앱 창 모드'를 켜면 Chrome/Whale 주소창 없는 독립 앱 창으로 열립니다.\n"
            "• 생성 시 실행 권한(+x)과 Nemo 신뢰 속성(metadata::trusted)을 자동 설정해 경고 없이 바로 실행됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("바탕화면 아이콘 작업 로그", height=120)

    # Section 1: Desktop location & one-click presets
    quick_sec = page.add_section("빠른 바탕화면 아이콘 생성")

    dir_row = StatusRow("바탕화면 경로", str(desktop_icons.get_desktop_dir()))
    quick_sec.add_row(dir_row)

    preset_box_row = SettingsWidget()
    preset_grid = Gtk.FlowBox()
    preset_grid.set_selection_mode(Gtk.SelectionMode.NONE)
    preset_grid.set_max_children_per_line(3)
    preset_grid.set_row_spacing(6)
    preset_grid.set_column_spacing(6)

    quick_items = [
        ("addon", "한국어 유틸리티 애드온"),
        ("chrome", "Google Chrome"),
        ("whale", "Naver Whale"),
        ("antigravity", "Antigravity IDE"),
        ("gdrive", "Google Drive 폴더"),
        ("taskmgr", "시스템 감시 (작업관리자)"),
    ]
    preset_buttons: list[tuple[str, Gtk.Button]] = []
    for pkey, plabel in quick_items:
        btn = Gtk.Button(label=f"+ {plabel}")
        preset_grid.add(btn)
        preset_buttons.append((pkey, btn))

    preset_box_row.pack_start(preset_grid, True, True, 0)
    quick_sec.add_row(preset_box_row)

    # Installed app picker row
    app_pick_row = SettingsWidget()
    app_pick_lbl = Gtk.Label(label="설치된 앱에서 추가")
    app_pick_lbl.set_xalign(0.0)
    app_combo = Gtk.ComboBoxText()
    app_combo.set_hexpand(True)
    app_add_btn = Gtk.Button(label="바탕화면에 복사")
    app_add_btn.set_tooltip_text("선택한 설치 앱의 바로가기를 바탕화면에 복사하고 신뢰 실행 권한을 부여합니다.")
    app_pick_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    app_pick_box.pack_start(app_combo, True, True, 0)
    app_pick_box.pack_start(app_add_btn, False, False, 0)
    app_pick_row.pack_start(app_pick_lbl, False, False, 0)
    app_pick_row.pack_end(app_pick_box, True, True, 0)
    quick_sec.add_row(app_pick_row)

    # Section 2: Custom shortcut creator
    custom_sec = page.add_section("사용자 지정 바탕화면 아이콘 만들기")

    kind_row = SettingsWidget()
    kind_lbl = Gtk.Label(label="바로가기 유형")
    kind_lbl.set_xalign(0.0)
    kind_combo = Gtk.ComboBoxText()
    kind_combo.append("command", "프로그램 / 명령어 실행")
    kind_combo.append("url", "웹사이트 / 웹앱 (URL)")
    kind_combo.append("folder", "폴더 바로가기")
    kind_combo.set_active_id("command")
    kind_row.pack_start(kind_lbl, False, False, 0)
    kind_row.pack_end(kind_combo, False, False, 0)
    custom_sec.add_row(kind_row)

    name_row = SettingsWidget()
    name_lbl = Gtk.Label(label="아이콘 이름")
    name_lbl.set_xalign(0.0)
    name_entry = Gtk.Entry()
    name_entry.set_placeholder_text("예: 내 프로젝트 / Google Drive 웹앱")
    name_entry.set_hexpand(True)
    name_row.pack_start(name_lbl, False, False, 0)
    name_row.pack_end(name_entry, True, True, 0)
    custom_sec.add_row(name_row)

    target_row = SettingsWidget()
    target_lbl = Gtk.Label(label="실행 명령 / 대상")
    target_lbl.set_xalign(0.0)
    target_entry = Gtk.Entry()
    target_entry.set_placeholder_text("실행 파일 경로, 명령어, URL 또는 폴더 경로")
    target_entry.set_hexpand(True)
    browse_target_btn = Gtk.Button(label="찾아보기")
    target_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    target_box.pack_start(target_entry, True, True, 0)
    target_box.pack_start(browse_target_btn, False, False, 0)
    target_row.pack_start(target_lbl, False, False, 0)
    target_row.pack_end(target_box, True, True, 0)
    custom_sec.add_row(target_row)

    icon_row = SettingsWidget()
    icon_lbl = Gtk.Label(label="아이콘 (선택)")
    icon_lbl.set_xalign(0.0)
    icon_entry = Gtk.Entry()
    icon_entry.set_placeholder_text("비우면 자동 설정 (아이콘 이름 또는 .png/.svg 파일)")
    icon_entry.set_hexpand(True)
    browse_icon_btn = Gtk.Button(label="이미지 선택")
    icon_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    icon_box.pack_start(icon_entry, True, True, 0)
    icon_box.pack_start(browse_icon_btn, False, False, 0)
    icon_row.pack_start(icon_lbl, False, False, 0)
    icon_row.pack_end(icon_box, True, True, 0)
    custom_sec.add_row(icon_row)

    terminal_switch = Switch(
        "터미널에서 실행 (CLI 프로그램용)",
        tooltip="명령어 실행 유형일 때 터미널 창을 열어 실행합니다.",
    )
    custom_sec.add_row(terminal_switch)

    webapp_switch = Switch(
        "웹앱 창 모드로 열기 (URL 유형, Chrome/Whale --app)",
        tooltip="브라우저 주소창 없는 독립 앱 창처럼 실행합니다.",
    )
    webapp_switch.content_widget.set_active(True)
    custom_sec.add_row(webapp_switch)

    create_action = ActionRow(
        "바탕화면 아이콘 생성",
        "실행 권한(+x)과 Nemo 신뢰 속성(metadata::trusted)을 자동 부여해 바로 실행됩니다.",
    )
    create_btn = Gtk.Button(label="바탕화면에 생성")
    create_btn.set_tooltip_text("입력한 정보로 .desktop 파일을 바탕화면에 생성합니다.")
    create_btn.get_style_context().add_class("suggested-action")
    create_action.add_action(create_btn)
    custom_sec.add_row(create_action)

    # Section 3: Existing desktop icons list
    list_sec = page.add_section("현재 바탕화면 아이콘 목록")

    # Columns: path_str, name, exec_cmd, filename
    store = Gtk.ListStore(str, str, str, str)
    tree = Gtk.TreeView(model=store)
    tree.set_headers_visible(True)
    tree.set_rules_hint(True)

    for idx, (col_title, expand) in enumerate(
        [("이름", False), ("실행 명령", True), ("파일명", False)],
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
    scroller.set_min_content_height(130)
    scroller.set_shadow_type(Gtk.ShadowType.IN)
    scroller.add(tree)

    tree_row = SettingsWidget()
    tree_row.pack_start(scroller, True, True, 0)
    list_sec.add_row(tree_row)

    manage_row = ActionRow("목록 관리", "선택한 바탕화면 아이콘을 실행하거나 삭제합니다.")
    run_sel_btn = Gtk.Button(label="실행")
    run_sel_btn.set_tooltip_text("목록에서 선택한 바탕화면 아이콘을 테스트 실행합니다.")
    del_sel_btn = Gtk.Button(label="삭제")
    del_sel_btn.set_tooltip_text("목록에서 선택한 바탕화면 .desktop 아이콘을 삭제합니다.")
    del_sel_btn.get_style_context().add_class("destructive-action")
    open_desktop_btn = Gtk.Button(label="바탕화면 폴더 열기")
    open_desktop_btn.set_tooltip_text("바탕화면 폴더를 파일 탐색기(Nemo)로 엽니다.")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("설치된 앱 목록과 현재 바탕화면 아이콘 목록을 새로 불러옵니다.")
    manage_row.add_action(run_sel_btn)
    manage_row.add_action(del_sel_btn)
    manage_row.add_action(open_desktop_btn)
    manage_row.add_action(refresh_btn)
    list_sec.add_row(manage_row)

    page.pack_start(log, False, True, 0)

    state: dict[str, object] = {
        "installed_apps": [],
        "shortcuts_by_path": {},
    }

    def refresh_installed_apps() -> None:
        apps = desktop_icons.list_installed_apps()
        state["installed_apps"] = apps
        app_combo.remove_all()
        for idx, app in enumerate(apps):
            app_combo.append(str(idx), f"{app.name}  ({app.desktop_path.name})")
        if apps:
            app_combo.set_active(0)

    def refresh_shortcuts(*_args) -> None:
        dir_row.set_value(str(desktop_icons.get_desktop_dir()))
        store.clear()
        shortcuts = desktop_icons.list_desktop_shortcuts()
        by_path = {}
        for sc in shortcuts:
            p_str = str(sc.path)
            by_path[p_str] = sc
            store.append([p_str, sc.name, sc.exec_cmd, sc.path.name])
        state["shortcuts_by_path"] = by_path
        update_selection_buttons()

    def get_selected_shortcut() -> Optional[desktop_icons.DesktopShortcutInfo]:
        model, it = tree.get_selection().get_selected()
        if it is None:
            return None
        p_str = model.get_value(it, 0)
        return state["shortcuts_by_path"].get(p_str)  # type: ignore[union-attr]

    def update_selection_buttons(*_args) -> None:
        has_sel = get_selected_shortcut() is not None
        run_sel_btn.set_sensitive(has_sel)
        del_sel_btn.set_sensitive(has_sel)

    def on_kind_changed(*_args) -> None:
        kind = kind_combo.get_active_id() or "command"
        if kind == "url":
            target_lbl.set_text("웹 주소 (URL)")
            target_entry.set_placeholder_text("예: https://drive.google.com")
            browse_target_btn.set_sensitive(False)
            terminal_switch.set_sensitive(False)
            webapp_switch.set_sensitive(True)
        elif kind == "folder":
            target_lbl.set_text("폴더 경로")
            target_entry.set_placeholder_text("예: ~/GoogleDrive 또는 ~/project")
            browse_target_btn.set_sensitive(True)
            terminal_switch.set_sensitive(False)
            webapp_switch.set_sensitive(False)
        else:
            target_lbl.set_text("실행 명령 / 파일")
            target_entry.set_placeholder_text("예: /usr/bin/gnome-system-monitor 또는 스크립트 경로")
            browse_target_btn.set_sensitive(True)
            terminal_switch.set_sensitive(True)
            webapp_switch.set_sensitive(False)

    def on_browse_target(*_args) -> None:
        kind = kind_combo.get_active_id() or "command"
        action = (
            Gtk.FileChooserAction.SELECT_FOLDER
            if kind == "folder"
            else Gtk.FileChooserAction.OPEN
        )
        title = "바로가기 대상 폴더 선택" if kind == "folder" else "실행 파일 선택"
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        dialog = Gtk.FileChooserDialog(
            title=title,
            transient_for=parent,
            action=action,
            buttons=("취소", Gtk.ResponseType.CANCEL, "선택", Gtk.ResponseType.ACCEPT),
        )
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            chosen = dialog.get_filename()
            if chosen:
                target_entry.set_text(chosen)
                if not name_entry.get_text().strip():
                    name_entry.set_text(Path(chosen).stem)
        dialog.destroy()

    def on_browse_icon(*_args) -> None:
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        dialog = Gtk.FileChooserDialog(
            title="아이콘 이미지 선택",
            transient_for=parent,
            action=Gtk.FileChooserAction.OPEN,
            buttons=("취소", Gtk.ResponseType.CANCEL, "선택", Gtk.ResponseType.ACCEPT),
        )
        flt = Gtk.FileFilter()
        flt.set_name("이미지 파일 (.png, .svg, .ico, .xpm)")
        for pat in ("*.png", "*.svg", "*.ico", "*.xpm", "*.PNG", "*.SVG"):
            flt.add_pattern(pat)
        dialog.add_filter(flt)
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            chosen = dialog.get_filename()
            if chosen:
                icon_entry.set_text(chosen)
        dialog.destroy()

    def on_create_custom(*_args) -> None:
        kind = kind_combo.get_active_id() or "command"
        ok, msg, _ = desktop_icons.create_desktop_shortcut(
            name=name_entry.get_text(),
            kind=kind,
            target=target_entry.get_text(),
            icon=icon_entry.get_text(),
            terminal=terminal_switch.content_widget.get_active(),
            web_app_mode=webapp_switch.content_widget.get_active(),
        )
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        if ok:
            refresh_shortcuts()

    def on_add_installed_app(*_args) -> None:
        idx_str = app_combo.get_active_id()
        if idx_str is None:
            return
        apps = state["installed_apps"]
        app = apps[int(idx_str)]  # type: ignore[index]
        ok, msg, _ = desktop_icons.copy_app_to_desktop(app.desktop_path)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_shortcuts()

    def on_quick_preset(preset_key: str) -> None:
        ok, msg, _ = desktop_icons.create_quick_preset(preset_key)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_shortcuts()

    def on_run_selected(*_args) -> None:
        sc = get_selected_shortcut()
        if sc is None:
            return
        ok, msg = desktop_icons.launch_desktop_shortcut(sc)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def on_delete_selected(*_args) -> None:
        sc = get_selected_shortcut()
        if sc is None:
            return
        ok, msg = desktop_icons.remove_desktop_shortcut(sc.path)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_shortcuts()

    def on_open_desktop(*_args) -> None:
        if desktop_icons.open_desktop_folder():
            log.log_line(f"[완료] 바탕화면 폴더를 열었습니다: {desktop_icons.get_desktop_dir()}")
        else:
            log.log_line("[오류] 파일 관리자를 실행하지 못했습니다.")

    for pkey, btn in preset_buttons:
        btn.connect("clicked", lambda _w, k=pkey: on_quick_preset(k))

    kind_combo.connect("changed", on_kind_changed)
    browse_target_btn.connect("clicked", on_browse_target)
    browse_icon_btn.connect("clicked", on_browse_icon)
    create_btn.connect("clicked", on_create_custom)
    app_add_btn.connect("clicked", on_add_installed_app)
    tree.get_selection().connect("changed", update_selection_buttons)
    run_sel_btn.connect("clicked", on_run_selected)
    del_sel_btn.connect("clicked", on_delete_selected)
    open_desktop_btn.connect("clicked", on_open_desktop)
    refresh_btn.connect("clicked", lambda *_: (refresh_installed_apps(), refresh_shortcuts()))

    on_kind_changed()
    refresh_installed_apps()
    refresh_shortcuts()
    return page
