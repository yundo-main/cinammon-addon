#!/usr/bin/env python3
"""Tab 1: Guided Korean input setup (four steps in order) plus optional key settings."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
from xapp.GSettingsWidgets import SettingsPage, Switch

from .. import hangul
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow

_DONE = "<span foreground='#2ec27e'><b>완료</b></span>"
_NEXT = "<span foreground='#e5a50a'><b>지금 할 차례</b></span>"
_WAIT = "<span foreground='#888888'>대기</span>"

_STEP_TITLES = (
    "1단계  한글 입력기 설치",
    "2단계  한영키 지정",
    "3단계  변환 속도 최적화",
    "4단계  다시 로그인",
)


def build_hangul_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "1단계부터 4단계까지 순서대로 누르면 한글 입력 설정이 끝납니다.",
            "• 앞 단계가 끝나야 다음 단계 버튼이 켜집니다. 이미 끝난 단계는 '완료'로 표시됩니다.\n"
            "• 1단계는 관리자 암호가 필요하며, fcitx5를 설치하고 기본 입력기로 지정합니다.\n"
            "• 3단계는 전환 팝업과 보조 전환키(Ctrl+Space 등)를 끄고 입력기를 다시 시작합니다. 기존 설정은 .bak으로 백업됩니다.\n"
            "• 4단계는 로그아웃 확인 창을 엽니다. 작업 중인 파일을 먼저 저장하세요. 이미 fcitx5로 로그인한 상태면 자동으로 완료됩니다.\n"
            "• 추가 설정은 필요한 것만 켜면 됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("한글 설정 작업 로그", height=130)

    # Section 1: Progress
    progress_sec = page.add_section("진행 상태")
    progress_rows = [StatusRow(title) for title in _STEP_TITLES]
    for row in progress_rows:
        progress_sec.add_row(row)

    # Section 2: Guided steps, one button each
    steps_sec = page.add_section("순서대로 누르기")
    install_btn = Gtk.Button()
    ralt_btn = Gtk.Button()
    speed_btn = Gtk.Button()
    logout_btn = Gtk.Button(label="로그아웃")
    step_buttons = [install_btn, ralt_btn, speed_btn, logout_btn]
    step_notes = (
        "fcitx5를 설치하고 기본 입력기로 지정합니다.",
        "오른쪽 Alt 키를 한영키로 사용합니다. 바로 적용됩니다.",
        "전환 지연을 줄이는 추천 설정을 저장하고 입력기를 다시 시작합니다.",
        "로그아웃한 뒤 다시 로그인하면 모든 프로그램에 적용됩니다.",
    )
    for title, note, btn in zip(_STEP_TITLES, step_notes, step_buttons):
        row = ActionRow(title, note)
        row.add_action(btn)
        steps_sec.add_row(row)

    # Section 3: Optional settings
    extra_sec = page.add_section("추가 설정 (선택)")
    rctrl_switch = Switch(
        "오른쪽 Ctrl을 한자키로 지정",
        tooltip="XKB 옵션 korean:rctrl_hanja를 적용합니다. 바로 반영됩니다.",
    )
    menu_key_disable_switch = Switch(
        "Menu 키(▤) 끄기",
        tooltip="한영키 옆의 Menu 키를 꺼서 실수로 우클릭 메뉴가 뜨는 것을 막습니다. 로그인할 때 자동 적용됩니다.",
    )
    menu_hangul_switch = Switch("앱 메뉴에서 한글 입력")
    key_repeat_guard_switch = Switch(
        "키 반복 유지 (백스페이스 길게 누르기 등)",
        tooltip="원격 데스크톱이 꺼 놓은 키 반복을 로그인할 때 자동으로 다시 켭니다.",
    )
    for switch in (rctrl_switch, menu_key_disable_switch, menu_hangul_switch, key_repeat_guard_switch):
        extra_sec.add_row(switch)

    repeat_row = ActionRow("키 반복 복구", "길게 눌러도 한 번만 입력될 때 바로 되돌립니다.")
    repeat_fix_btn = Gtk.Button(label="지금 복구")
    repeat_row.add_action(repeat_fix_btn)
    extra_sec.add_row(repeat_row)

    ralt_off_row = ActionRow("한영키 지정 해제", "오른쪽 Alt를 원래 Alt 키로 되돌립니다.")
    ralt_off_btn = Gtk.Button(label="해제")
    ralt_off_row.add_action(ralt_off_btn)
    extra_sec.add_row(ralt_off_row)

    page.pack_start(log, False, True, 0)

    # State sync guard to avoid firing saves while refreshing UI
    syncing = {"flag": False}

    def report(ok: bool, msg: str) -> None:
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def refresh_status(*_args) -> None:
        syncing["flag"] = True
        try:
            st = hangul.get_status()
            steps = hangul.get_setup_steps(st, hangul.is_fcitx_session())
            current = steps.index(False) if False in steps else len(steps)
            for idx, (row, btn) in enumerate(zip(progress_rows, step_buttons)):
                row.set_value(_DONE if idx < current else _NEXT if idx == current else _WAIT, markup=True)
                btn.set_sensitive(idx <= current and not log.busy)
                ctx = btn.get_style_context()
                if idx == current:
                    ctx.add_class("suggested-action")
                else:
                    ctx.remove_class("suggested-action")

            packages_ready = st.fcitx5_installed and st.fcitx5_hangul_installed
            if steps[0]:
                install_btn.set_label("다시 설치")
            else:
                install_btn.set_label("기본 입력기로 지정" if packages_ready else "설치")
            ralt_btn.set_label("다시 적용" if steps[1] else "지정")
            speed_btn.set_label("다시 적용" if steps[2] else "최적화")

            rctrl_switch.content_widget.set_active(st.rctrl_hanja_enabled)
            menu_key_disable_switch.content_widget.set_active(st.menu_key_disabled)
            key_repeat_guard_switch.content_widget.set_active(st.key_repeat_guard_enabled)
            menu_hangul_switch.content_widget.set_active(st.cinnamon_menu_hangul_enabled)
            menu_hangul_switch.set_sensitive(st.ibus_hangul_installed)
            menu_hangul_switch.set_tooltip_text(
                "앱 메뉴 검색창과 Alt+F2 실행창에서 한글을 입력합니다."
                if st.ibus_hangul_installed
                else "ibus-hangul 패키지를 설치하면 켤 수 있습니다."
            )
            ralt_off_btn.set_sensitive(st.ralt_hangul_enabled)
        finally:
            syncing["flag"] = False

    def make_fcitx5_default() -> None:
        res = hangul.switch_im_to_fcitx5()
        if not res.ok:
            report(False, f"기본 입력기 지정 실패: {res.stderr.strip()}")
            return
        report(True, "fcitx5를 기본 입력기로 지정했습니다.")
        report(*hangul.restart_active_im())

    def on_install(*_args) -> None:
        st = hangul.get_status()
        if st.fcitx5_installed and st.fcitx5_hangul_installed and st.active_im_config != "fcitx5":
            make_fcitx5_default()
            refresh_status()
            return

        def _after_install(rc: int) -> None:
            if rc == 0:
                make_fcitx5_default()
            refresh_status()

        log.run_command(
            hangul.build_install_fcitx5_cmd(),
            task_name="한글 입력기 설치",
            on_complete=_after_install,
            disable_widgets=step_buttons,
        )

    def set_xkb_keys(ralt: bool, rctrl: bool) -> None:
        report(*hangul.update_korean_xkb_keys(ralt_hangul=ralt, rctrl_hanja=rctrl, apply_now=True))
        refresh_status()

    def on_optimize(*_args) -> None:
        ok, lines = hangul.optimize_fcitx5_config()
        for line in lines:
            log.log_line(f"[fcitx5] {line}")
        if ok:
            report(*hangul.restart_active_im())
        refresh_status()

    def on_logout(*_args) -> None:
        if not hangul.request_logout():
            report(False, "로그아웃 창을 열지 못했습니다. 앱 메뉴에서 직접 로그아웃해 주세요.")

    def on_switch(switch: Switch, apply) -> None:
        if not syncing["flag"]:
            report(*apply(switch.content_widget.get_active()))
            refresh_status()

    def on_rctrl_toggled(*_args) -> None:
        if not syncing["flag"]:
            set_xkb_keys(hangul.get_status().ralt_hangul_enabled, rctrl_switch.content_widget.get_active())

    def on_repeat_fix_now(*_args) -> None:
        report(*hangul.restore_key_repeat_now())

    install_btn.connect("clicked", on_install)
    ralt_btn.connect("clicked", lambda *_: set_xkb_keys(True, hangul.get_status().rctrl_hanja_enabled))
    speed_btn.connect("clicked", on_optimize)
    logout_btn.connect("clicked", on_logout)
    rctrl_switch.content_widget.connect("notify::active", on_rctrl_toggled)
    for switch, apply in (
        (menu_key_disable_switch, hangul.set_menu_key_disabled),
        (menu_hangul_switch, hangul.set_cinnamon_menu_hangul),
        (key_repeat_guard_switch, hangul.set_key_repeat_guard),
    ):
        switch.content_widget.connect("notify::active", lambda *_a, s=switch, f=apply: on_switch(s, f))
    repeat_fix_btn.connect("clicked", on_repeat_fix_now)
    ralt_off_btn.connect("clicked", lambda *_: set_xkb_keys(False, hangul.get_status().rctrl_hanja_enabled))

    refresh_status()
    return page
