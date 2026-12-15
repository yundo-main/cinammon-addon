#!/usr/bin/env python3
"""Tab 3: Antigravity IDE local installer and desktop menu registration."""

from __future__ import annotations

import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import antigravity
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_antigravity_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "로컬 패키지나 압축 해제 폴더에서 Antigravity IDE를 설치하고 앱 메뉴에 등록합니다.",
            "• 지원 형식: .deb(시스템 설치), .tar.gz / .tar.xz / .zip / .AppImage / 압축 해제된 폴더(로컬 설치).\n"
            "• 로컬 설치 시 지정한 폴더(기본 ~/.local/opt/antigravity-ide)로 복사되고 앱 메뉴 바로가기(.desktop)가 자동 생성됩니다.\n"
            "• 다운로드 폴더에 이미 풀어 둔 Antigravity IDE 폴더가 있다면 '폴더 선택' 후 '설치 실행'으로 깔끔하게 정식 등록할 수 있습니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("Antigravity IDE 설치 로그", height=140)

    # Section 1: Installed status
    status_sec = page.add_section("현재 Antigravity IDE 설치 상태")
    installed_row = StatusRow("설치 상태")
    exec_row = StatusRow("실행 파일 경로")
    desktop_row = StatusRow("앱 메뉴 바로가기 (.desktop)")
    status_sec.add_row(installed_row)
    status_sec.add_row(exec_row)
    status_sec.add_row(desktop_row)

    manage_row = ActionRow("빠른 실행 및 관리", "설치된 Antigravity IDE를 실행하거나 로컬 설치를 제거합니다.")
    launch_btn = Gtk.Button(label="실행")
    launch_btn.set_tooltip_text("설치된 Antigravity IDE를 바로 실행합니다.")
    uninstall_btn = Gtk.Button(label="로컬 설치 제거")
    uninstall_btn.set_tooltip_text("사용자 로컬 설치 폴더와 앱 메뉴 바로가기(.desktop)를 삭제합니다.")
    uninstall_btn.get_style_context().add_class("destructive-action")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("Antigravity IDE 설치 상태와 바로가기 등록 여부를 다시 확인합니다.")
    manage_row.add_action(launch_btn)
    manage_row.add_action(uninstall_btn)
    manage_row.add_action(refresh_btn)
    status_sec.add_row(manage_row)

    # Section 2: Local package / folder installer
    install_sec = page.add_section("로컬 파일 또는 폴더에서 설치")

    source_row = SettingsWidget()
    source_label = Gtk.Label(label="설치 파일/폴더")
    source_label.set_xalign(0.0)
    source_entry = Gtk.Entry()
    source_entry.set_placeholder_text(".deb / .tar.gz / .tar.xz / .zip / .AppImage / 실행파일 또는 폴더 선택")
    source_entry.set_hexpand(True)
    pick_file_btn = Gtk.Button(label="파일 선택")
    pick_file_btn.set_tooltip_text(".deb, .tar.gz, .tar.xz, .zip, .AppImage 또는 실행 파일을 선택합니다.")
    pick_dir_btn = Gtk.Button(label="폴더 선택")
    pick_dir_btn.set_tooltip_text("이미 압축이 풀려 있는 Antigravity IDE 폴더를 선택합니다.")
    source_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    source_box.pack_start(source_entry, True, True, 0)
    source_box.pack_start(pick_file_btn, False, False, 0)
    source_box.pack_start(pick_dir_btn, False, False, 0)
    source_row.pack_start(source_label, False, False, 0)
    source_row.pack_end(source_box, True, True, 0)
    install_sec.add_row(source_row)

    dest_row = SettingsWidget()
    dest_label = Gtk.Label(label="로컬 설치 대상 경로")
    dest_label.set_xalign(0.0)
    dest_entry = Gtk.Entry()
    dest_entry.set_text(str(antigravity.DEFAULT_INSTALL_DIR))
    dest_entry.set_hexpand(True)
    dest_row.pack_start(dest_label, False, False, 0)
    dest_row.pack_end(dest_entry, True, True, 0)
    install_sec.add_row(dest_row)

    shortcut_switch = Switch(
        "앱 메뉴(.desktop) 바로가기 자동 등록",
        tooltip="~/.local/share/applications/antigravity-ide.desktop 파일을 생성합니다.",
    )
    shortcut_switch.content_widget.set_active(True)
    install_sec.add_row(shortcut_switch)

    run_install_row = ActionRow(
        "설치 시작",
        ".deb 파일은 pkexec로 시스템 설치하며, 압축/AppImage/폴더는 사용자 로컬 경로에 설치합니다.",
    )
    install_btn = Gtk.Button(label="설치 실행")
    install_btn.set_tooltip_text("선택한 파일 또는 폴더에서 Antigravity IDE 설치를 시작합니다.")
    install_btn.get_style_context().add_class("suggested-action")
    run_install_row.add_action(install_btn)
    install_sec.add_row(run_install_row)

    page.pack_start(log, False, True, 0)

    state: dict[str, Path | None] = {"exec_path": None}

    def refresh_status(*_args) -> None:
        dest = Path(dest_entry.get_text().strip() or str(antigravity.DEFAULT_INSTALL_DIR)).expanduser()
        st = antigravity.get_status(install_dir=dest)
        state["exec_path"] = st.exec_path

        if st.installed:
            tag = "시스템 패키지(.deb)" if st.install_type == "deb" else "사용자 로컬 설치"
            installed_row.set_value(f"<span foreground='#2ec27e'><b>설치됨 ({tag})</b></span>", markup=True)
            exec_row.set_value(str(st.exec_path) if st.exec_path else "-")
            launch_btn.set_sensitive(st.exec_path is not None)
            uninstall_btn.set_sensitive(st.install_type == "local" or st.desktop_file is not None)
        else:
            installed_row.set_value("<span foreground='#888888'>미설치</span>", markup=True)
            exec_row.set_value("-")
            launch_btn.set_sensitive(False)
            uninstall_btn.set_sensitive(st.desktop_file is not None)

        desktop_row.set_value(str(st.desktop_file) if st.desktop_file else "미등록")

    def choose_path(action: Gtk.FileChooserAction, title: str) -> None:
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        dialog = Gtk.FileChooserDialog(
            title=title,
            transient_for=parent,
            action=action,
            buttons=("취소", Gtk.ResponseType.CANCEL, "선택", Gtk.ResponseType.ACCEPT),
        )
        if action == Gtk.FileChooserAction.OPEN:
            pkg_filter = Gtk.FileFilter()
            pkg_filter.set_name("설치 패키지 (.deb, .tar.*, .zip, .AppImage)")
            for pattern in ("*.deb", "*.tar.gz", "*.tgz", "*.tar.xz", "*.txz", "*.zip", "*.AppImage"):
                pkg_filter.add_pattern(pattern)
            dialog.add_filter(pkg_filter)

            all_filter = Gtk.FileFilter()
            all_filter.set_name("모든 파일")
            all_filter.add_pattern("*")
            dialog.add_filter(all_filter)

        if dialog.run() == Gtk.ResponseType.ACCEPT:
            chosen = dialog.get_filename()
            if chosen:
                source_entry.set_text(chosen)
        dialog.destroy()

    def on_install_clicked(*_args) -> None:
        raw_src = source_entry.get_text().strip()
        if not raw_src:
            log.log_line("[안내] 먼저 설치할 파일 또는 폴더를 선택해 주세요.")
            return
        src = Path(raw_src).expanduser()
        if not src.exists():
            log.log_line(f"[오류] 경로가 존재하지 않습니다: {src}")
            return

        if antigravity.is_deb_file(src):
            cmd = antigravity.build_install_deb_cmd(src)
            log.run_command(
                cmd,
                task_name="Antigravity IDE (.deb) 설치",
                on_complete=lambda _rc: refresh_status(),
                disable_widgets=[install_btn, uninstall_btn],
            )
            return

        dest = Path(dest_entry.get_text().strip() or str(antigravity.DEFAULT_INSTALL_DIR)).expanduser()
        reg_shortcut = shortcut_switch.content_widget.get_active()
        install_btn.set_sensitive(False)
        uninstall_btn.set_sensitive(False)
        log.set_busy(True, "Antigravity IDE 로컬 설치 진행 중...")
        log.log_line(f"\n=== Antigravity IDE 로컬 설치 시작: {src} ===")

        def _worker() -> None:
            try:
                ok, msg, _ = antigravity.install_local_package(
                    source_path=src,
                    install_dir=dest,
                    register_shortcut=reg_shortcut,
                )
            except Exception as exc:
                ok, msg = False, f"설치 중 예외 발생: {exc}"

            def _done() -> bool:
                install_btn.set_sensitive(True)
                uninstall_btn.set_sensitive(True)
                log.set_busy(False, "로컬 설치 완료" if ok else "로컬 설치 실패")
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
                refresh_status()
                return False

            GLib.idle_add(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def on_launch_clicked(*_args) -> None:
        exe = state.get("exec_path")
        if exe and antigravity.launch_antigravity(exe):
            log.log_line(f"[완료] Antigravity IDE를 실행했습니다: {exe}")
        else:
            log.log_line("[오류] Antigravity IDE 실행에 실패했습니다.")

    def on_uninstall_clicked(*_args) -> None:
        dest = Path(dest_entry.get_text().strip() or str(antigravity.DEFAULT_INSTALL_DIR)).expanduser()
        ok, msg = antigravity.uninstall_local(install_dir=dest)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    pick_file_btn.connect(
        "clicked",
        lambda *_: choose_path(Gtk.FileChooserAction.OPEN, "Antigravity IDE 설치 파일 선택"),
    )
    pick_dir_btn.connect(
        "clicked",
        lambda *_: choose_path(Gtk.FileChooserAction.SELECT_FOLDER, "Antigravity IDE 폴더 선택"),
    )
    install_btn.connect("clicked", on_install_clicked)
    launch_btn.connect("clicked", on_launch_clicked)
    uninstall_btn.connect("clicked", on_uninstall_clicked)
    refresh_btn.connect("clicked", refresh_status)

    refresh_status()
    return page
