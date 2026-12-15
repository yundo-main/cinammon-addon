#!/usr/bin/env python3
"""Tab 5: Linux Task Manager tools and Ctrl+Shift+Esc shortcut management."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import taskmgr
from .widgets import ActionRow, HelpBanner, LogConsole, ShortcutCaptureButton, StatusRow


def build_taskmgr_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "Windows와 동일한 Ctrl+Shift+Esc 작업관리자 단축키와 모니터링 도구를 관리합니다.",
            "• 기본 GUI(시스템 감시): 별도 설치 없이 바로 사용 가능하며 프로세스 종료와 CPU·메모리·네트워크를 확인합니다.\n"
            "• htop / btop: 가볍고 빠른 터미널 기반 모니터링 도구입니다.\n"
            "• Mission Center (Flatpak): Windows 11 작업관리자와 유사한 UI에 GPU 모니터링까지 지원합니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("작업관리자 설정 로그", height=130)

    # Section 1: Global Shortcut (Ctrl+Shift+Esc)
    sc_sec = page.add_section("작업관리자 단축키 (Ctrl + Shift + Esc)")

    shortcut_switch = Switch(
        "작업관리자 전역 단축키 활성화",
        tooltip="Cinnamon 사용자 지정 바로 가기에 작업관리자 실행 단축키를 등록합니다.",
    )
    sc_sec.add_row(shortcut_switch)

    target_row = SettingsWidget()
    target_label = Gtk.Label(label="단축키로 실행할 작업관리자")
    target_label.set_xalign(0.0)
    target_combo = Gtk.ComboBoxText()
    target_combo.append("gnome_system_monitor", "시스템 감시 (기본 GUI, 추천)")
    target_combo.append("mission_center", "Mission Center (Windows 11 스타일, Flatpak)")
    target_combo.append("btop", "btop (터미널 컬러 모니터)")
    target_combo.append("htop", "htop (터미널 프로세스 모니터)")
    target_combo.set_active_id("gnome_system_monitor")
    target_row.pack_start(target_label, False, False, 0)
    target_row.pack_end(target_combo, False, False, 0)
    sc_sec.add_row(target_row)

    key_row = SettingsWidget()
    key_label = Gtk.Label(label="실행 단축키")
    key_label.set_xalign(0.0)
    accel_btn = ShortcutCaptureButton(initial_accel=taskmgr.DEFAULT_TASKMGR_ACCEL)
    key_row.pack_start(key_label, False, False, 0)
    key_row.pack_end(accel_btn, False, False, 0)
    sc_sec.add_row(key_row)

    sc_action_row = ActionRow(
        "단축키 저장 및 적용",
        "기본값은 Windows와 동일한 Ctrl + Shift + Esc 입니다.",
    )
    reset_default_btn = Gtk.Button(label="Ctrl+Shift+Esc 복원")
    reset_default_btn.set_tooltip_text("단축키 입력값을 기본값(Ctrl+Shift+Esc)으로 되돌립니다.")
    apply_sc_btn = Gtk.Button(label="단축키 적용")
    apply_sc_btn.set_tooltip_text("설정한 작업관리자 단축키를 Cinnamon 전역 단축키에 즉시 저장합니다.")
    apply_sc_btn.get_style_context().add_class("suggested-action")
    sc_action_row.add_action(reset_default_btn)
    sc_action_row.add_action(apply_sc_btn)
    sc_sec.add_row(sc_action_row)

    # Section 2: Installed Task Manager Apps
    apps_sec = page.add_section("작업관리자 도구 실행 및 설치")

    gnome_row = StatusRow("시스템 감시 (gnome-system-monitor)")
    term_row = StatusRow("터미널 도구 (htop / btop)")
    mc_row = StatusRow("Mission Center (Flatpak)")
    apps_sec.add_row(gnome_row)
    apps_sec.add_row(term_row)
    apps_sec.add_row(mc_row)

    gnome_action = ActionRow("시스템 감시 (기본 GUI)", "프로세스 종료, CPU·메모리·네트워크·디스크 모니터링")
    run_gnome_btn = Gtk.Button(label="바로 실행")
    run_gnome_btn.set_tooltip_text("Linux Mint 기본 시스템 감시(gnome-system-monitor) 창을 엽니다.")
    gnome_action.add_action(run_gnome_btn)
    apps_sec.add_row(gnome_action)

    term_action = ActionRow("터미널 작업관리자 (htop / btop)", "가볍고 빠른 CLI/TUI 리소스 모니터링 도구")
    install_term_btn = Gtk.Button(label="htop / btop 설치")
    install_term_btn.set_tooltip_text("관리자 권한(pkexec)으로 htop과 btop 패키지를 설치합니다.")
    run_btop_btn = Gtk.Button(label="btop 실행")
    run_btop_btn.set_tooltip_text("새 터미널 창에서 btop 리소스 모니터를 실행합니다.")
    run_htop_btn = Gtk.Button(label="htop 실행")
    run_htop_btn.set_tooltip_text("새 터미널 창에서 htop 프로세스 모니터를 실행합니다.")
    term_action.add_action(install_term_btn)
    term_action.add_action(run_btop_btn)
    term_action.add_action(run_htop_btn)
    apps_sec.add_row(term_action)

    mc_action = ActionRow("Mission Center (Flatpak)", "Windows 11 작업관리자 스타일 UI + GPU 모니터링 지원")
    install_mc_btn = Gtk.Button(label="설치")
    install_mc_btn.set_tooltip_text("Flathub에서 Mission Center(Flatpak)를 설치합니다.")
    run_mc_btn = Gtk.Button(label="실행")
    run_mc_btn.set_tooltip_text("설치된 Mission Center를 실행합니다.")
    remove_mc_btn = Gtk.Button(label="제거")
    remove_mc_btn.set_tooltip_text("Mission Center(Flatpak)를 제거합니다.")
    remove_mc_btn.get_style_context().add_class("destructive-action")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("작업관리자 도구 설치 상태와 단축키 상태를 다시 확인합니다.")
    mc_action.add_action(install_mc_btn)
    mc_action.add_action(run_mc_btn)
    mc_action.add_action(remove_mc_btn)
    mc_action.add_action(refresh_btn)
    apps_sec.add_row(mc_action)

    page.pack_start(log, False, True, 0)

    busy_buttons = [install_term_btn, install_mc_btn, remove_mc_btn]

    def refresh_status(*_args) -> None:
        st = taskmgr.get_status()
        shortcut_switch.content_widget.set_active(st.shortcut_enabled)
        accel_btn.set_accel(st.shortcut_binding)
        target_combo.set_active_id(taskmgr.target_key_from_command(st.shortcut_command))

        gnome_row.set_value(
            "<span foreground='#2ec27e'><b>설치됨</b></span>" if st.gnome_monitor_installed else "미설치",
            markup=st.gnome_monitor_installed,
        )
        run_gnome_btn.set_sensitive(st.gnome_monitor_installed)

        term_parts = []
        if st.htop_installed:
            term_parts.append("htop 설치됨")
        if st.btop_installed:
            term_parts.append("btop 설치됨")
        if term_parts:
            term_row.set_value(f"<span foreground='#2ec27e'><b>{', '.join(term_parts)}</b></span>", markup=True)
        else:
            term_row.set_value("<span foreground='#888888'>미설치</span>", markup=True)
        run_btop_btn.set_sensitive(st.btop_installed)
        run_htop_btn.set_sensitive(st.htop_installed)

        if st.mission_center_installed:
            mc_row.set_value("<span foreground='#2ec27e'><b>설치됨</b></span>", markup=True)
            install_mc_btn.set_label("재설치")
            run_mc_btn.set_sensitive(True)
            remove_mc_btn.set_sensitive(True)
        else:
            mc_row.set_value(
                "<span foreground='#888888'>미설치</span>" if st.flatpak_available else "Flatpak 미설치",
                markup=st.flatpak_available,
            )
            install_mc_btn.set_label("설치")
            install_mc_btn.set_sensitive(st.flatpak_available)
            run_mc_btn.set_sensitive(False)
            remove_mc_btn.set_sensitive(False)

    def on_apply_shortcut(*_args) -> None:
        if shortcut_switch.content_widget.get_active():
            target = target_combo.get_active_id() or "gnome_system_monitor"
            accel = accel_btn.get_accel() or taskmgr.DEFAULT_TASKMGR_ACCEL
            ok, msg = taskmgr.enable_taskmgr_shortcut(target_key=target, accel=accel)
        else:
            ok, msg = taskmgr.disable_taskmgr_shortcut()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_launch(target_key: str) -> None:
        ok, msg = taskmgr.launch_task_manager(target_key)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    reset_default_btn.connect("clicked", lambda *_: accel_btn.set_accel(taskmgr.DEFAULT_TASKMGR_ACCEL))
    apply_sc_btn.connect("clicked", on_apply_shortcut)
    run_gnome_btn.connect("clicked", lambda *_: on_launch("gnome_system_monitor"))
    run_btop_btn.connect("clicked", lambda *_: on_launch("btop"))
    run_htop_btn.connect("clicked", lambda *_: on_launch("htop"))
    run_mc_btn.connect("clicked", lambda *_: on_launch("mission_center"))
    refresh_btn.connect("clicked", refresh_status)

    install_term_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            taskmgr.build_install_terminal_tools_cmd(),
            task_name="htop / btop 설치",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        ),
    )
    install_mc_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            taskmgr.build_install_mission_center_cmd(),
            task_name="Mission Center (Flatpak) 설치",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        ),
    )
    remove_mc_btn.connect(
        "clicked",
        lambda *_: log.run_command(
            taskmgr.build_remove_mission_center_cmd(),
            task_name="Mission Center 제거",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        ),
    )

    refresh_status()
    return page
