#!/usr/bin/env python3
"""Tab: Chrome Remote Desktop Mint-compatible installer, :0 live-display patch, and manual viewer."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
from xapp.GSettingsWidgets import SettingsPage, Switch

from .. import crd
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_crd_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "Chrome Remote Desktop을 Mint 22.x 호환 설치하고, 현재 실제 화면(:0)을 그대로 실시간 제어하도록 설정합니다.",
            "• 권장 순서: ① 'CRD 설치(Mint 호환)' → ② '현재 화면(:0) 실시간 공유 적용' → ③ '원격 등록 페이지(Headless)'에서 명령 복사·실행 → ④ '서비스 시작/재시작'.\n"
            "• 부팅 직후 원격 접속: '자동 로그인 + 즉시 잠금'을 켜면 PC 전원만 켜도 15초 내 원격 온라인이 되며, 물리 화면은 잠금 상태로 보호됩니다.\n"
            "• libxtst6 호환: Ubuntu 24.04(Mint 22.x)의 2:1.2.3 버전에 맞게 자동 리패키징 후 apt-mark hold로 보호합니다.\n"
            "• 상세 절차와 트러블슈팅은 아래 '전체 매뉴얼 보기' 버튼에서 언제든 확인할 수 있습니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("Chrome Remote Desktop 로그", height=130)

    # Section 1: Live status
    status_sec = page.add_section("Chrome Remote Desktop 현재 상태")
    pkg_row = StatusRow("패키지 설치 상태")
    svc_row = StatusRow("호스트 서비스 상태")
    mode_row = StatusRow("화면 공유 모드")
    boot_row = StatusRow("부팅 원격 준비 (자동 로그인 / 잠금)")
    host_row = StatusRow("Google 계정 등록 / Xwrapper")
    status_sec.add_row(pkg_row)
    status_sec.add_row(svc_row)
    status_sec.add_row(mode_row)
    status_sec.add_row(boot_row)
    status_sec.add_row(host_row)

    # Section 2: Install & Display :0 patch
    install_sec = page.add_section("설치 및 현재 화면(:0) 실시간 공유 설정")

    pkg_action = ActionRow(
        "Chrome Remote Desktop 패키지 관리",
        "공식 .deb를 내려받아 libxtst6 호환 리패키징·apt-mark hold·그룹·Xwrapper까지 한 번에 설정합니다.",
    )
    install_btn = Gtk.Button(label="CRD 설치 (Mint 호환)")
    install_btn.set_tooltip_text("공식 .deb를 다운로드해 Linux Mint 22.x 호환 리패키징 후 설치합니다.")
    install_btn.get_style_context().add_class("suggested-action")
    remove_btn = Gtk.Button(label="제거")
    remove_btn.set_tooltip_text("chrome-remote-desktop 서비스와 패키지를 완전히 제거합니다.")
    remove_btn.get_style_context().add_class("destructive-action")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("현재 설치·서비스·DISPLAY 연결 상태를 다시 확인합니다.")
    pkg_action.add_action(install_btn)
    pkg_action.add_action(remove_btn)
    pkg_action.add_action(refresh_btn)
    install_sec.add_row(pkg_action)

    mode_action = ActionRow(
        "화면 공유 모드 전환",
        "기본 가상 세션(:20) 대신 현재 모니터(:0)를 그대로 실시간 공유하도록 shared_lib.py를 패치·복원합니다.",
    )
    patch0_btn = Gtk.Button(label="현재 화면(:0) 공유 적용")
    patch0_btn.set_tooltip_text("shared_lib.py 원본을 백업(.orig)한 뒤 현재 모니터(:0) 직결 패치를 적용합니다.")
    patch0_btn.get_style_context().add_class("suggested-action")
    restore_btn = Gtk.Button(label="가상 세션(:20) 복원")
    restore_btn.set_tooltip_text("백업해 둔 shared_lib.py.orig로 되돌려 별도 가상 세션(:20) 모드를 사용합니다.")
    session_btn = Gtk.Button(label="세션 스크립트 생성")
    session_btn.set_tooltip_text("~/.chrome-remote-desktop-session에 독립 D-Bus Cinnamon2D 폴백 스크립트를 저장합니다.")
    mode_action.add_action(patch0_btn)
    mode_action.add_action(restore_btn)
    mode_action.add_action(session_btn)
    install_sec.add_row(mode_action)

    # Section 2.5: Boot-time remote readiness (Auto-login + Auto-lock)
    boot_sec = page.add_section("부팅 직후 원격 접속 설정 (로그인 전 자동 준비)")

    autologin_action = ActionRow(
        "LightDM 부팅 자동 로그인",
        "PC 전원을 켜면 자동으로 바탕화면 세션(:0)을 열어 15초 내 원격 접속이 가능하도록 합니다. (보안을 위해 아래 '자동 화면 잠금'과 함께 사용 권장)",
    )
    autologin_lock_btn = Gtk.Button(label="자동 로그인 + 잠금 켜기 (추천)")
    autologin_lock_btn.set_tooltip_text("LightDM 자동 로그인과 로그인 직후 자동 화면 잠금을 한 번에 활성화합니다. (보안 유지 + 부팅 즉시 원격 대기)")
    autologin_lock_btn.get_style_context().add_class("suggested-action")
    autologin_only_btn = Gtk.Button(label="자동 로그인만 켜기")
    autologin_only_btn.set_tooltip_text("잠금 없이 부팅 시 바로 바탕화면으로 자동 로그인합니다.")
    autologin_off_btn = Gtk.Button(label="자동 로그인 끄기")
    autologin_off_btn.set_tooltip_text("자동 로그인 설정을 해제하고 일반 로그인 화면을 사용합니다.")
    autologin_action.add_action(autologin_lock_btn)
    autologin_action.add_action(autologin_only_btn)
    autologin_action.add_action(autologin_off_btn)
    boot_sec.add_row(autologin_action)

    lock_on_login_switch = Switch(
        "로그인 직후 자동 화면 잠금 (cinnamon-screensaver)",
        tooltip="자동 로그인 2초 뒤 즉시 잠금 화면을 띄워 물리적 보안을 유지하면서 원격 데스크톱 접속·잠금 해제를 허용합니다.",
    )
    boot_sec.add_row(lock_on_login_switch)
    boot_sec.add_note(
        "참고: 자동 로그인 사용 시 최초 1회 로그인 키링(Keyring) 잠금 해제 창이 뜰 수 있습니다. "
        "'자동 로그인만 켜기'와 '자동 로그인 + 잠금 켜기' 중 원하는 방식을 자유롭게 전환할 수 있습니다."
    )

    # Section 3: Service control & Registration & Manual
    svc_sec = page.add_section("서비스 제어 · 호스트 등록 · 매뉴얼")

    svc_action = ActionRow(
        "호스트 서비스 제어 (systemd)",
        "chrome-remote-desktop@사용자 서비스를 시작·재시작·중지하거나 부팅 자동 실행을 설정합니다.",
    )
    start_svc_btn = Gtk.Button(label="시작 / 재시작")
    start_svc_btn.set_tooltip_text("chrome-remote-desktop 호스트 서비스를 시작(또는 재시작)하고 부팅 자동 실행을 켭니다.")
    start_svc_btn.get_style_context().add_class("suggested-action")
    stop_svc_btn = Gtk.Button(label="중지")
    stop_svc_btn.set_tooltip_text("실행 중인 Chrome Remote Desktop 호스트 서비스를 중지합니다.")
    svc_action.add_action(start_svc_btn)
    svc_action.add_action(stop_svc_btn)
    svc_sec.add_row(svc_action)

    link_action = ActionRow(
        "Google 원격 등록 페이지 및 매뉴얼",
        "브라우저에서 원격 호스트를 등록하거나 저장된 한국어 매뉴얼을 바로 열어봅니다.",
    )
    headless_btn = Gtk.Button(label="원격 등록 (Headless)")
    headless_btn.set_tooltip_text("https://remotedesktop.google.com/headless 를 열어 등록 명령을 발급받습니다.")
    access_btn = Gtk.Button(label="원격 접속 페이지")
    access_btn.set_tooltip_text("https://remotedesktop.google.com/access 를 열어 온라인 상태와 연결을 확인합니다.")
    manual_btn = Gtk.Button(label="전체 매뉴얼 보기")
    manual_btn.set_tooltip_text("docs/chrome-remote-desktop-manual.md 저장 문서를 팝업 창으로 엽니다.")
    link_action.add_action(headless_btn)
    link_action.add_action(access_btn)
    link_action.add_action(manual_btn)
    svc_sec.add_row(link_action)

    page.pack_start(log, False, True, 0)

    busy_buttons = [
        install_btn,
        remove_btn,
        patch0_btn,
        restore_btn,
        start_svc_btn,
        stop_svc_btn,
        autologin_lock_btn,
        autologin_only_btn,
        autologin_off_btn,
    ]
    syncing = {"flag": False}

    def refresh_status(*_args) -> None:
        syncing["flag"] = True
        try:
            st = crd.get_status()
            if st.installed:
                hold_txt = " · 업데이트 보류(hold)" if st.held else ""
                ver_txt = GLib.markup_escape_text(st.version or "")
                pkg_row.set_value(f"<span foreground='#2ec27e'><b>설치됨 ({ver_txt}{hold_txt})</b></span>", markup=True)
                install_btn.set_label("재설치 (Mint 호환)")
            else:
                pkg_row.set_value("<span foreground='#888888'>미설치</span>", markup=True)
                install_btn.set_label("CRD 설치 (Mint 호환)")

            if st.service_active:
                en_txt = "부팅 자동 실행 ON" if st.service_enabled else "자동 실행 OFF"
                dpy_txt = f" · DISPLAY={st.active_host_display}" if st.active_host_display else ""
                svc_row.set_value(
                    f"<span foreground='#2ec27e'><b>실행 중 ({en_txt}{GLib.markup_escape_text(dpy_txt)})</b></span>",
                    markup=True,
                )
            else:
                svc_row.set_value("<span foreground='#888888'>중지됨</span>", markup=True)

            if st.display0_patched:
                mode_row.set_value("<span foreground='#2ec27e'><b>현재 화면(:0) 실시간 공유 패치 적용됨</b></span>", markup=True)
            elif st.installed:
                mode_row.set_value("<span foreground='#e5a50a'>기본 가상 세션(:20) 모드</span>", markup=True)
            else:
                mode_row.set_value("-")

            if st.lightdm_autologin_enabled and st.lock_on_login_enabled:
                boot_row.set_value("<span foreground='#2ec27e'><b>자동 로그인 ON · 자동 잠금 ON (보안 원격 대기)</b></span>", markup=True)
            elif st.lightdm_autologin_enabled:
                boot_row.set_value("<span foreground='#e5a50a'><b>자동 로그인 ON · 잠금 OFF (바로 바탕화면)</b></span>", markup=True)
            elif st.lock_on_login_enabled:
                boot_row.set_value("자동 로그인 OFF · 자동 잠금 ON")
            else:
                boot_row.set_value("<span foreground='#888888'>자동 로그인 OFF (수동 로그인 후 원격 시작)</span>", markup=True)

            reg_txt = "호스트 등록됨" if st.host_registered else "미등록 (Headless 등록 필요)"
            xw_txt = "Xwrapper 허용됨" if st.xwrapper_anybody else "Xwrapper=console"
            host_row.set_value(f"{reg_txt} · {xw_txt}")

            lock_on_login_switch.content_widget.set_active(st.lock_on_login_enabled)
            remove_btn.set_sensitive(st.installed)
            patch0_btn.set_sensitive(st.installed)
            restore_btn.set_sensitive(st.installed and st.display0_patched)
            start_svc_btn.set_sensitive(st.installed)
            stop_svc_btn.set_sensitive(st.service_active)
            autologin_off_btn.set_sensitive(st.lightdm_autologin_enabled)
        finally:
            syncing["flag"] = False

    def on_install(*_args) -> None:
        crd.ensure_session_script()
        log.run_command(
            crd.build_install_crd_cmd(),
            task_name="Chrome Remote Desktop (Mint 호환) 설치",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_remove(*_args) -> None:
        log.run_command(
            crd.build_remove_crd_cmd(),
            task_name="Chrome Remote Desktop 제거",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_patch0(*_args) -> None:
        crd.ensure_session_script()
        log.run_command(
            crd.build_patch_display0_cmd(),
            task_name="현재 화면(:0) 실시간 공유 패치",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_restore(*_args) -> None:
        log.run_command(
            crd.build_restore_virtual_cmd(),
            task_name="가상 세션(:20) 모드 복원",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_session_script(*_args) -> None:
        ok, msg = crd.ensure_session_script()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_start_svc(*_args) -> None:
        st = crd.get_status()
        action = "restart" if st.service_active else "enable-now"
        log.run_command(
            crd.build_service_cmd(action),
            task_name="Chrome Remote Desktop 서비스 시작/재시작",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_stop_svc(*_args) -> None:
        log.run_command(
            crd.build_service_cmd("stop"),
            task_name="Chrome Remote Desktop 서비스 중지",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_autologin_with_lock(*_args) -> None:
        def _after(rc: int) -> None:
            if rc == 0:
                ok, msg = crd.set_lock_on_login(True)
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
            refresh_status()

        log.run_command(
            crd.build_lightdm_autologin_cmd(True),
            task_name="LightDM 자동 로그인 + 자동 잠금 활성화",
            on_complete=_after,
            disable_widgets=busy_buttons,
        )

    def on_autologin_only(*_args) -> None:
        def _after(rc: int) -> None:
            if rc == 0:
                ok, msg = crd.set_lock_on_login(False)
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
            refresh_status()

        log.run_command(
            crd.build_lightdm_autologin_cmd(True),
            task_name="LightDM 자동 로그인(잠금 없음) 활성화",
            on_complete=_after,
            disable_widgets=busy_buttons,
        )

    def on_autologin_off(*_args) -> None:
        def _after(rc: int) -> None:
            if rc == 0:
                ok, msg = crd.set_lock_on_login(False)
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
            refresh_status()

        log.run_command(
            crd.build_lightdm_autologin_cmd(False),
            task_name="LightDM 자동 로그인 비활성화",
            on_complete=_after,
            disable_widgets=busy_buttons,
        )

    def on_lock_switch_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = crd.set_lock_on_login(lock_on_login_switch.content_widget.get_active())
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_show_manual(*_args) -> None:
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        dialog = Gtk.Dialog(
            title="Chrome Remote Desktop 매뉴얼",
            transient_for=parent,
            modal=True,
        )
        dialog.add_button("닫기", Gtk.ResponseType.CLOSE)
        dialog.set_default_size(680, 520)

        text_view = Gtk.TextView()
        text_view.set_editable(False)
        text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        text_view.set_monospace(True)
        text_view.set_left_margin(10)
        text_view.set_right_margin(10)
        text_view.set_top_margin(8)
        text_view.set_bottom_margin(8)
        text_view.get_buffer().set_text(crd.read_manual_text())

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.add(text_view)

        area = dialog.get_content_area()
        area.pack_start(scroller, True, True, 0)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    install_btn.connect("clicked", on_install)
    remove_btn.connect("clicked", on_remove)
    refresh_btn.connect("clicked", refresh_status)
    patch0_btn.connect("clicked", on_patch0)
    restore_btn.connect("clicked", on_restore)
    session_btn.connect("clicked", on_session_script)
    start_svc_btn.connect("clicked", on_start_svc)
    stop_svc_btn.connect("clicked", on_stop_svc)
    autologin_lock_btn.connect("clicked", on_autologin_with_lock)
    autologin_only_btn.connect("clicked", on_autologin_only)
    autologin_off_btn.connect("clicked", on_autologin_off)
    lock_on_login_switch.content_widget.connect("notify::active", on_lock_switch_toggled)
    headless_btn.connect("clicked", lambda *_: crd.open_url(crd.CRD_HEADLESS_URL))
    access_btn.connect("clicked", lambda *_: crd.open_url(crd.CRD_ACCESS_URL))
    manual_btn.connect("clicked", on_show_manual)

    refresh_status()
    return page
