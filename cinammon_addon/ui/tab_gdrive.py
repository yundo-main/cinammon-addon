#!/usr/bin/env python3
"""Tab 4: Clean, minimal Google Drive integration for Nemo file explorer visibility."""

from __future__ import annotations

import threading

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
from xapp.GSettingsWidgets import SettingsPage, Switch

from .. import gdrive
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_gdrive_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "Google Drive를 ~/GoogleDrive에 마운트해 파일 탐색기(Nemo)에서 로컬 폴더처럼 사용합니다.",
            "• 최초 사용 순서: ① '필수 도구 설치'(필요 시) → ② 'Google 계정 추가'(브라우저 로그인) → ③ '탐색기에 연결'.\n"
            "• 연결되면 Nemo 탐색기 왼쪽 장치 목록에 GoogleDrive가 나타나며 IDE·터미널에서도 직접 접근할 수 있습니다.\n"
            "• '로그인 시 자동으로 탐색기에 연결'을 켜 두면 재부팅 후에도 자동으로 마운트됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("Google Drive 로그", height=120)

    # Section 1: Simple status & explorer controls
    main_sec = page.add_section("Google Drive (파일 탐색기 연동)")

    state_row = StatusRow("연결 상태")
    account_row = StatusRow("연결된 계정")
    explorer_row = StatusRow("탐색기(Nemo) 표시 위치")
    main_sec.add_row(state_row)
    main_sec.add_row(account_row)
    main_sec.add_row(explorer_row)

    autostart_switch = Switch(
        "로그인 시 자동으로 탐색기에 연결",
        tooltip="부팅 후 별도 조작 없이 Nemo 파일 탐색기 왼쪽 사이드바에서 Google Drive를 바로 열 수 있습니다.",
    )
    main_sec.add_row(autostart_switch)

    action_row = ActionRow(
        "Google Drive 연결 관리",
        "계정 연결 후 '탐색기에 연결'을 누르면 파일 탐색기(Nemo) 왼쪽 사이드바에 Google Drive가 바로 표시됩니다.",
    )
    connect_btn = Gtk.Button(label="탐색기에 연결")
    connect_btn.set_tooltip_text("Google Drive를 ~/GoogleDrive에 마운트하고 파일 탐색기(Nemo)로 바로 엽니다.")
    connect_btn.get_style_context().add_class("suggested-action")
    open_btn = Gtk.Button(label="탐색기에서 열기")
    open_btn.set_tooltip_text("마운트된 ~/GoogleDrive 폴더를 파일 탐색기(Nemo)로 엽니다.")
    disconnect_btn = Gtk.Button(label="연결 해제")
    disconnect_btn.set_tooltip_text("현재 Google Drive 마운트 서비스를 중지합니다.")
    auth_btn = Gtk.Button(label="Google 계정 추가")
    auth_btn.set_tooltip_text("터미널과 브라우저를 열어 새 Google Drive 계정 OAuth 인증을 진행합니다.")
    install_btn = Gtk.Button(label="필수 도구 설치")
    install_btn.set_tooltip_text("관리자 권한(pkexec)으로 rclone 및 fuse3 패키지를 설치합니다.")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("현재 마운트 상태와 연결된 계정 정보를 다시 확인합니다.")

    action_row.add_action(install_btn)
    action_row.add_action(auth_btn)
    action_row.add_action(connect_btn)
    action_row.add_action(open_btn)
    action_row.add_action(disconnect_btn)
    action_row.add_action(refresh_btn)
    main_sec.add_row(action_row)

    main_sec.add_note(
        "연결되면 파일 탐색기(Nemo) 왼쪽 사이드바의 'Google Drive' 또는 ~/GoogleDrive 폴더에서 바로 사용할 수 있습니다."
    )

    page.pack_start(log, False, True, 0)

    syncing = {"flag": False}
    state: dict[str, str] = {"remote": "", "mount_dir": str(gdrive.DEFAULT_MOUNT_DIR)}

    def _pick_default_remote(st: gdrive.GDriveStatus) -> str:
        if st.configured_remote:
            return st.configured_remote
        drive_remotes = [r.name for r in st.remotes if r.remote_type == "drive"]
        if drive_remotes:
            return drive_remotes[0]
        if st.remotes:
            return st.remotes[0].name
        return ""

    def refresh_status(*_args) -> None:
        syncing["flag"] = True
        try:
            st = gdrive.get_status()
            tools_ready = st.rclone_installed and st.fuse3_installed
            remote = _pick_default_remote(st)
            state["remote"] = remote
            state["mount_dir"] = str(st.configured_mount_dir)

            install_btn.set_visible(not tools_ready)
            auth_btn.set_sensitive(st.rclone_installed)

            if not tools_ready:
                state_row.set_value("<span foreground='#e5a50a'>필수 도구(rclone/fuse3) 설치 필요</span>", markup=True)
            elif st.is_mounted or st.service_active:
                state_row.set_value("<span foreground='#2ec27e'><b>연결됨 (탐색기에서 사용 가능)</b></span>", markup=True)
            else:
                state_row.set_value("<span foreground='#888888'>연결되지 않음</span>", markup=True)

            if remote:
                account_row.set_value(f"<span foreground='#2ec27e'><b>{GLib.markup_escape_text(remote)}</b></span>", markup=True)
            else:
                account_row.set_value("<span foreground='#e5a50a'>계정 미등록 ('Google 계정 추가' 필요)</span>", markup=True)

            explorer_row.set_value(str(st.configured_mount_dir))

            autostart_switch.content_widget.set_active(st.service_enabled or not st.service_exists)
            autostart_switch.set_sensitive(tools_ready and bool(remote))

            connect_btn.set_sensitive(tools_ready and bool(remote))
            connect_btn.set_label("다시 연결" if st.is_mounted else "탐색기에 연결")
            open_btn.set_sensitive(st.is_mounted or st.configured_mount_dir.exists())
            disconnect_btn.set_sensitive(st.is_mounted or st.service_active)
        finally:
            syncing["flag"] = False

    def on_install_tools(*_args) -> None:
        log.run_command(
            gdrive.build_install_rclone_cmd(),
            task_name="Google Drive 필수 도구(rclone/fuse3) 설치",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=[install_btn, auth_btn, connect_btn],
        )

    def on_auth(*_args) -> None:
        ok, msg = gdrive.launch_rclone_config_terminal(remote_name=state["remote"] or "gdrive")
        log.log_line(f"{'[안내]' if ok else '[오류]'} {msg}")

    def on_connect(*_args) -> None:
        remote = state["remote"]
        if not remote:
            log.log_line("[안내] 먼저 'Google 계정 추가'를 눌러 Google 로그인을 완료해 주세요.")
            return

        enable_auto = autostart_switch.content_widget.get_active()
        connect_btn.set_sensitive(False)
        disconnect_btn.set_sensitive(False)
        log.set_busy(True, "탐색기에 Google Drive 연결 중...")
        log.log_line(f"\n=== Google Drive 연결 시작 ({remote}) ===")

        def _worker() -> None:
            ok, msg = gdrive.setup_and_start_mount(
                remote_name=remote,
                mount_dir=gdrive.DEFAULT_MOUNT_DIR,
                enable_autostart=enable_auto,
                vfs_cache_mode="full",
            )

            def _done() -> bool:
                connect_btn.set_sensitive(True)
                log.set_busy(False, "연결 완료" if ok else "연결 실패")
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
                refresh_status()
                if ok:
                    gdrive.open_mount_folder(gdrive.DEFAULT_MOUNT_DIR)
                return False

            GLib.idle_add(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def on_autostart_toggled(*_args) -> None:
        if syncing["flag"] or not state["remote"]:
            return
        enable_auto = autostart_switch.content_widget.get_active()
        ok, msg = gdrive.setup_and_start_mount(
            remote_name=state["remote"],
            mount_dir=gdrive.DEFAULT_MOUNT_DIR,
            enable_autostart=enable_auto,
            vfs_cache_mode="full",
        )
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_disconnect(*_args) -> None:
        ok, msg = gdrive.stop_mount(disable_autostart=False)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_open_explorer(*_args) -> None:
        if gdrive.open_mount_folder(gdrive.DEFAULT_MOUNT_DIR):
            log.log_line(f"[완료] 탐색기에서 Google Drive를 열었습니다: {gdrive.DEFAULT_MOUNT_DIR}")
        else:
            log.log_line("[오류] 파일 탐색기를 실행하지 못했습니다.")

    install_btn.connect("clicked", on_install_tools)
    auth_btn.connect("clicked", on_auth)
    connect_btn.connect("clicked", on_connect)
    open_btn.connect("clicked", on_open_explorer)
    disconnect_btn.connect("clicked", on_disconnect)
    refresh_btn.connect("clicked", refresh_status)
    autostart_switch.content_widget.connect("notify::active", on_autostart_toggled)

    refresh_status()
    return page
