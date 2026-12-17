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
            "Google Antigravity를 공식 APT 저장소로 원클릭 설치·자동 업데이트하거나 로컬 파일에서 설치합니다.",
            "• 공식 APT 설치(추천): Google 서명 키와 공식 APT 저장소를 자동 등록해 설치하며, 이후 Linux Mint 업데이트 관리자(mintUpdate)와 apt upgrade로 자동 업데이트됩니다.\n"
            "• 로컬 설치: .deb(시스템 설치), .tar.gz / .tar.xz / .zip / .AppImage / 압축 해제된 폴더(기본 ~/.local/opt/antigravity-ide)도 함께 지원합니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("Antigravity IDE 설치 로그", height=140)

    # Section 1: Installed status
    status_sec = page.add_section("현재 Antigravity 설치 상태")
    installed_row = StatusRow("설치 상태")
    apt_ver_row = StatusRow("APT 버전 / 최신 후보")
    apt_repo_row = StatusRow("공식 APT 저장소")
    exec_row = StatusRow("실행 파일 경로")
    desktop_row = StatusRow("앱 메뉴 바로가기 (.desktop)")
    status_sec.add_row(installed_row)
    status_sec.add_row(apt_ver_row)
    status_sec.add_row(apt_repo_row)
    status_sec.add_row(exec_row)
    status_sec.add_row(desktop_row)

    manage_row = ActionRow("빠른 실행 및 관리", "설치된 Antigravity를 실행하거나 로컬 설치를 제거합니다.")
    launch_btn = Gtk.Button(label="실행")
    launch_btn.set_tooltip_text("설치된 Antigravity를 바로 실행합니다.")
    uninstall_btn = Gtk.Button(label="로컬 설치 제거")
    uninstall_btn.set_tooltip_text("사용자 로컬 설치 폴더와 로컬 .desktop 바로가기를 삭제합니다.")
    uninstall_btn.get_style_context().add_class("destructive-action")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("Antigravity 설치 상태와 APT 버전을 다시 확인합니다.")
    manage_row.add_action(launch_btn)
    manage_row.add_action(uninstall_btn)
    manage_row.add_action(refresh_btn)
    status_sec.add_row(manage_row)

    # Section 2: Official APT repository install / update / remove
    apt_sec = page.add_section("공식 APT 저장소 설치 · 자동 업데이트 (추천)")
    apt_row = ActionRow(
        "Google Antigravity (APT)",
        "공식 서명 키와 APT 저장소(antigravity-debian)를 자동 등록하고 antigravity 패키지를 설치·업데이트합니다.",
    )
    apt_install_btn = Gtk.Button(label="APT 설치")
    apt_install_btn.set_tooltip_text("Google Antigravity 공식 APT 저장소를 등록하고 최신 패키지를 설치합니다.")
    apt_install_btn.get_style_context().add_class("suggested-action")
    apt_update_btn = Gtk.Button(label="업데이트")
    apt_update_btn.set_tooltip_text("APT 저장소에서 Antigravity 최신 버전으로 업그레이드합니다.")
    apt_remove_btn = Gtk.Button(label="APT 제거")
    apt_remove_btn.set_tooltip_text("APT로 설치된 antigravity 패키지를 제거합니다.")
    apt_remove_btn.get_style_context().add_class("destructive-action")
    apt_row.add_action(apt_install_btn)
    apt_row.add_action(apt_update_btn)
    apt_row.add_action(apt_remove_btn)
    apt_sec.add_row(apt_row)

    # Section 3: Local package / folder installer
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
            tag_map = {
                "apt": "공식 APT 패키지",
                "deb": "시스템 패키지(.deb)",
                "local": "사용자 로컬 설치",
            }
            tag = tag_map.get(st.install_type, st.install_type)
            installed_row.set_value(f"<span foreground='#2ec27e'><b>설치됨 ({tag})</b></span>", markup=True)
            exec_row.set_value(str(st.exec_path) if st.exec_path else "-")
            launch_btn.set_sensitive(st.exec_path is not None)
            uninstall_btn.set_sensitive(
                st.install_type == "local" or (antigravity.APPLICATIONS_DIR / antigravity.DESKTOP_FILE_NAME).exists()
            )
        else:
            installed_row.set_value("<span foreground='#888888'>미설치</span>", markup=True)
            exec_row.set_value("-")
            launch_btn.set_sensitive(False)
            uninstall_btn.set_sensitive((antigravity.APPLICATIONS_DIR / antigravity.DESKTOP_FILE_NAME).exists())

        if st.apt_installed:
            if st.apt_update_available:
                apt_ver_row.set_value(
                    f"<span foreground='#e5a50a'><b>{st.apt_version} → {st.apt_candidate} 업데이트 가능</b></span>",
                    markup=True,
                )
            else:
                apt_ver_row.set_value(f"<span foreground='#2ec27e'><b>{st.apt_version} (최신)</b></span>", markup=True)
        elif st.apt_candidate:
            apt_ver_row.set_value(f"미설치 (설치 가능: {st.apt_candidate})")
        else:
            apt_ver_row.set_value("미설치 (APT 설치 시 자동 등록)")

        if st.apt_repo_configured:
            apt_repo_row.set_value("<span foreground='#2ec27e'><b>등록됨 (antigravity-debian)</b></span>", markup=True)
        else:
            apt_repo_row.set_value("미등록")

        apt_install_btn.set_sensitive(not st.apt_installed)
        apt_update_btn.set_sensitive(st.apt_installed)
        apt_remove_btn.set_sensitive(st.apt_installed)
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

    all_action_btns = [apt_install_btn, apt_update_btn, apt_remove_btn, install_btn, uninstall_btn]

    apt_install_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            antigravity.build_install_apt_cmd(),
            task_name="Google Antigravity 공식 APT 설치",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=all_action_btns,
        ),
    )
    apt_update_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            antigravity.build_update_apt_cmd(),
            task_name="Google Antigravity APT 업데이트",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=all_action_btns,
        ),
    )
    apt_remove_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            antigravity.build_remove_apt_cmd(),
            task_name="Google Antigravity APT 제거",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=all_action_btns,
        ),
    )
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
