#!/usr/bin/env python3
"""Tab: Guided Chrome Remote Desktop setup (five steps in order) plus optional settings."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
from xapp.GSettingsWidgets import SettingsPage, Switch

from .. import crd
from .widgets import (
    STEP_DONE,
    STEP_NEXT,
    STEP_WAIT,
    ActionRow,
    HelpBanner,
    LogConsole,
    StatusRow,
    set_suggested,
)

_STEP_TITLES = (
    "1단계  설치",
    "2단계  현재 화면 공유",
    "3단계  구글 계정 등록",
    "4단계  원격 서비스 켜기",
    "5단계  다른 기기에서 접속",
)

_STEP_NOTES = (
    "Chrome Remote Desktop을 민트에 맞게 설치합니다.",
    "지금 보고 있는 화면을 그대로 공유합니다. 등록보다 먼저 적용해야 별도 화면이 생기지 않습니다.",
    "등록 페이지에서 Debian Linux 명령을 복사한 뒤, 터미널에 붙여넣고 PIN을 정합니다. "
    "페이지에서 .deb 파일은 받지 않아도 됩니다.",
    "원격 접속을 켜고, PC를 켤 때마다 자동으로 시작하게 합니다.",
    "휴대폰이나 다른 PC에서 접속되는지 확인합니다.",
)

_CONNECT_GUIDE = (
    "1. 다른 기기에서 remotedesktop.google.com/access 를 열거나 Chrome 원격 데스크톱 앱을 켭니다.\n\n"
    "2. 아래 계정으로 로그인합니다. 계정이 다르면 이 PC가 목록에 나오지 않습니다.\n"
    "    {owner}\n\n"
    "3. 목록에서 이 PC를 누르고, 등록할 때 정한 PIN을 입력합니다.\n"
    "    이 PC에서 목록을 열면 '이 기기'가 아니라 '원격 기기'에 나올 수 있습니다. 접속에는 문제가 없습니다.\n\n"
    "PC가 오프라인으로 나오면 4단계를 다시 누르세요."
)

# Registration happens in a terminal, so look for the result every 3 seconds for up to 15 minutes
_REGISTER_POLL_SECONDS = 3
_REGISTER_POLL_LIMIT = 300


def build_crd_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "1단계부터 5단계까지 순서대로 누르면 다른 기기에서 이 PC에 접속할 수 있습니다.",
            "• 앞 단계가 끝나야 다음 단계 버튼이 켜집니다. 이미 끝난 단계는 '완료'로 표시됩니다.\n"
            "• 1단계와 2단계는 관리자 암호가 필요합니다. 설치 파일은 자동으로 받습니다.\n"
            "• 3단계는 [등록 페이지 열기]에서 시작 → 다음 → 승인을 누르고 Debian Linux 명령을 복사합니다. "
            "이어서 [터미널 열기]를 누르고 Ctrl+Shift+V로 붙여넣은 뒤 PIN을 정합니다.\n"
            "• 등록 명령에는 인증 코드가 들어 있습니다. 애드온은 이 명령을 저장하지 않으며, 다른 사람에게 보내지 마세요.\n"
            "• 3단계를 마치면 4단계가 자동으로 완료될 수 있습니다.\n"
            "• 5단계는 등록한 것과 같은 구글 계정으로 접속해야 합니다.\n"
            "• 추가 설정은 필요한 것만 켜면 됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("원격 데스크톱 작업 로그", height=130)

    # Section 1: Progress
    progress_sec = page.add_section("진행 상태")
    progress_rows = [StatusRow(title) for title in _STEP_TITLES]
    owner_row = StatusRow("등록된 구글 계정")
    screen_row = StatusRow("공유 중인 화면")
    for row in (*progress_rows, owner_row, screen_row):
        progress_sec.add_row(row)

    # Section 2: Guided steps
    steps_sec = page.add_section("순서대로 누르기")
    install_btn = Gtk.Button()
    share_btn = Gtk.Button()
    register_btn = Gtk.Button(label="등록 페이지 열기")
    terminal_btn = Gtk.Button(label="터미널 열기")
    service_btn = Gtk.Button()
    connect_btn = Gtk.Button(label="접속 방법 보기")
    step_buttons = (
        (install_btn,),
        (share_btn,),
        (register_btn, terminal_btn),
        (service_btn,),
        (connect_btn,),
    )
    for title, note, buttons in zip(_STEP_TITLES, _STEP_NOTES, step_buttons):
        row = ActionRow(title, note)
        for btn in buttons:
            row.add_action(btn)
        steps_sec.add_row(row)

    # Section 3: Optional settings
    extra_sec = page.add_section("추가 설정 (선택)")
    autologin_switch = Switch(
        "부팅하면 자동 로그인",
        tooltip="PC를 켜기만 해도 원격 접속이 됩니다. 화면 잠금도 함께 켜지고 꺼집니다.",
    )
    lock_switch = Switch(
        "로그인 직후 화면 잠금",
        tooltip="자동 로그인한 뒤 바로 화면을 잠가, PC 앞의 다른 사람이 쓰지 못하게 합니다.",
    )
    extra_sec.add_row(autologin_switch)
    extra_sec.add_row(lock_switch)

    service_row = ActionRow("원격 서비스", "접속이 안 될 때 다시 시작하거나, 원격 접속을 잠시 멈춥니다.")
    restart_btn = Gtk.Button(label="재시작")
    stop_btn = Gtk.Button(label="중지")
    service_row.add_action(restart_btn)
    service_row.add_action(stop_btn)
    extra_sec.add_row(service_row)

    virtual_row = ActionRow("가상 화면으로 되돌리기", "현재 화면 대신 별도의 새 화면을 쓰는 원래 방식으로 되돌립니다.")
    virtual_btn = Gtk.Button(label="되돌리기")
    virtual_row.add_action(virtual_btn)
    extra_sec.add_row(virtual_row)

    remove_row = ActionRow("Chrome Remote Desktop 제거", "원격 서비스를 끄고 프로그램을 삭제합니다.")
    remove_btn = Gtk.Button(label="제거")
    remove_btn.get_style_context().add_class("destructive-action")
    remove_row.add_action(remove_btn)
    extra_sec.add_row(remove_row)

    # Section 4: Help
    help_sec = page.add_section("도움말")
    help_row = ActionRow("상세 도움말", "같은 1~5단계 순서의 설명과 문제 해결 방법입니다.")
    manual_btn = Gtk.Button(label="열기")
    help_row.add_action(manual_btn)
    help_sec.add_row(help_row)

    page.pack_start(log, False, True, 0)

    busy_widgets = [
        *(btn for buttons in step_buttons for btn in buttons),
        autologin_switch,
        restart_btn,
        stop_btn,
        virtual_btn,
        remove_btn,
    ]
    state = {"syncing": False, "poll_id": 0, "polls": 0}

    def report(ok: bool, msg: str) -> None:
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def refresh_status(*_args) -> None:
        if log.busy:
            return
        state["syncing"] = True
        try:
            st = crd.get_status()
            steps = crd.get_setup_steps(st)
            current = steps.index(False) if False in steps else len(steps)
            for idx, (row, buttons) in enumerate(zip(progress_rows, step_buttons)):
                row.set_value(STEP_DONE if idx < current else STEP_NEXT if idx == current else STEP_WAIT, markup=True)
                for btn in buttons:
                    btn.set_sensitive(idx <= current)
                    set_suggested(btn, idx == current)

            install_btn.set_label("다시 설치" if steps[0] else "설치")
            share_btn.set_label("다시 적용" if steps[1] else "적용")
            service_btn.set_label("다시 켜기" if steps[3] else "켜기")

            if st.host_registered:
                owner_row.set_value(st.host_owner or "등록됨 (계정 확인 불가)")
            else:
                owner_row.set_value("아직 등록하지 않음")

            if not st.service_active or not st.active_host_display:
                screen_row.set_value("-")
            elif st.active_host_display.split(".")[0] == ":0":
                screen_row.set_value("현재 화면 (:0)")
            else:
                display = GLib.markup_escape_text(st.active_host_display)
                screen_row.set_value(
                    f"<span foreground='#e5a50a'><b>별도 가상 화면 ({display})</b></span>", markup=True
                )

            autologin_switch.content_widget.set_active(st.lightdm_autologin_enabled)
            lock_switch.content_widget.set_active(st.lock_on_login_enabled)
            autologin_switch.set_sensitive(True)
            restart_btn.set_sensitive(st.installed and st.host_registered)
            stop_btn.set_sensitive(st.service_active)
            virtual_btn.set_sensitive(st.display0_patched)
            remove_btn.set_sensitive(st.installed)
        finally:
            state["syncing"] = False

    def run(cmd: list[str], task_name: str, on_success=None) -> None:
        def _after(rc: int) -> None:
            if rc == 0 and on_success:
                on_success()
            refresh_status()

        log.run_command(cmd, task_name=task_name, on_complete=_after, disable_widgets=busy_widgets)

    def on_install(*_args) -> None:
        crd.ensure_session_script()
        run(crd.build_install_crd_cmd(), "Chrome Remote Desktop 설치")

    def on_share(*_args) -> None:
        crd.ensure_session_script()
        run(crd.build_patch_display0_cmd(), "현재 화면 공유 적용")

    def open_page(url: str) -> None:
        if not crd.open_url(url):
            report(False, f"브라우저를 열지 못했습니다. 직접 열어 주세요: {url}")

    def stop_polling(*_args) -> None:
        if state["poll_id"]:
            GLib.source_remove(state["poll_id"])
            state["poll_id"] = 0

    def poll_registration() -> bool:
        state["polls"] += 1
        if crd.is_host_registered():
            state["poll_id"] = 0
            report(True, "구글 계정 등록을 확인했습니다.")
            refresh_status()
            # Google's command also starts the service, which takes a few seconds
            state["poll_id"] = GLib.timeout_add_seconds(8, refresh_after_register)
            return False
        if state["polls"] >= _REGISTER_POLL_LIMIT:
            state["poll_id"] = 0
            return False
        return True

    def refresh_after_register() -> bool:
        state["poll_id"] = 0
        refresh_status()
        return False

    def on_terminal(*_args) -> None:
        if not crd.open_registration_terminal():
            report(False, "터미널을 열지 못했습니다. 터미널을 직접 열어 복사한 명령을 붙여넣어 주세요.")
            return
        log.log_line("[안내] 열린 터미널에 복사한 명령을 붙여넣으세요 (Ctrl+Shift+V).")
        if not crd.is_host_registered():
            stop_polling()
            state["polls"] = 0
            state["poll_id"] = GLib.timeout_add_seconds(_REGISTER_POLL_SECONDS, poll_registration)

    def on_service(*_args) -> None:
        st = crd.get_status()
        action = "restart" if st.service_active and st.service_enabled else "enable-now"
        run(crd.build_service_cmd(action), "원격 서비스 켜기")

    def on_autologin_toggled(*_args) -> None:
        if state["syncing"]:
            return
        enabled = autologin_switch.content_widget.get_active()
        run(
            crd.build_lightdm_autologin_cmd(enabled),
            "자동 로그인 켜기" if enabled else "자동 로그인 끄기",
            on_success=lambda: report(*crd.set_lock_on_login(enabled)),
        )

    def on_lock_toggled(*_args) -> None:
        if state["syncing"]:
            return
        report(*crd.set_lock_on_login(lock_switch.content_widget.get_active()))
        refresh_status()

    def make_dialog(title: str, width: int, height: int) -> Gtk.Dialog:
        toplevel = page.get_toplevel()
        dialog = Gtk.Dialog(
            title=title,
            transient_for=toplevel if isinstance(toplevel, Gtk.Window) else None,
            modal=True,
        )
        dialog.set_default_size(width, height)
        return dialog

    def on_connect_guide(*_args) -> None:
        dialog = make_dialog("다른 기기에서 접속하기", 520, -1)
        dialog.add_button("접속 페이지 열기", Gtk.ResponseType.OK)
        dialog.add_button("닫기", Gtk.ResponseType.CLOSE)
        guide = Gtk.Label(label=_CONNECT_GUIDE.format(owner=crd.get_host_owner() or "등록할 때 쓴 구글 계정"))
        guide.set_xalign(0.0)
        guide.set_line_wrap(True)
        guide.set_selectable(True)
        guide.set_can_focus(False)
        guide.set_property("margin", 14)
        dialog.get_content_area().pack_start(guide, True, True, 0)
        dialog.show_all()
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            open_page(crd.CRD_ACCESS_URL)

    def on_show_manual(*_args) -> None:
        dialog = make_dialog("원격 데스크톱 도움말", 680, 520)
        dialog.add_button("닫기", Gtk.ResponseType.CLOSE)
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
        dialog.get_content_area().pack_start(scroller, True, True, 0)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    install_btn.connect("clicked", on_install)
    share_btn.connect("clicked", on_share)
    register_btn.connect("clicked", lambda *_: open_page(crd.CRD_HEADLESS_URL))
    terminal_btn.connect("clicked", on_terminal)
    service_btn.connect("clicked", on_service)
    connect_btn.connect("clicked", on_connect_guide)
    autologin_switch.content_widget.connect("notify::active", on_autologin_toggled)
    lock_switch.content_widget.connect("notify::active", on_lock_toggled)
    restart_btn.connect("clicked", lambda *_: run(crd.build_service_cmd("restart"), "원격 서비스 재시작"))
    stop_btn.connect("clicked", lambda *_: run(crd.build_service_cmd("stop"), "원격 서비스 중지"))
    virtual_btn.connect("clicked", lambda *_: run(crd.build_restore_virtual_cmd(), "가상 화면으로 되돌리기"))
    remove_btn.connect("clicked", lambda *_: run(crd.build_remove_crd_cmd(), "Chrome Remote Desktop 제거"))
    manual_btn.connect("clicked", on_show_manual)
    page.connect("destroy", stop_polling)

    refresh_status()
    return page
