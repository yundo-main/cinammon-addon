#!/usr/bin/env python3
"""Tab 1: Korean/English toggle key mapping and fcitx5 responsiveness optimization."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import hangul
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_hangul_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "한영키 매핑, Menu 키 비활성화, 앱 메뉴 한글 입력, fcitx5 전환·지연 최적화를 한 번에 설정합니다.",
            "• 오른쪽 Alt 한영키 / Menu 키 비활성화: 일반 앱과 Cinnamon에 즉시 반영되며 로그인 시 자동 유지됩니다.\n"
            "• Cinnamon 앱 메뉴 한영키: 앱 메뉴 검색창·Alt+F2 실행창에서 한글 입력이 안 될 때 켜세요.\n"
            "• 지연 최적화: 전환 팝업을 끄고 단일 Hangul 트리거를 지정해 전환 반응속도를 높입니다.\n"
            "• fcitx5 전환: 'fcitx5 설치' 시 im-config 자동 전환 및 즉시 시작까지 함께 처리됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("한영키·입력기 작업 로그", height=130)

    # Section 1: Current status
    status_sec = page.add_section("현재 한영 입력기 상태")
    im_cfg_row = StatusRow("im-config 설정 입력기")
    im_run_row = StatusRow("현재 실행 중인 입력기")
    fcitx5_row = StatusRow("fcitx5 + fcitx5-hangul 패키지")
    opt_row = StatusRow("지연 최적화 적용 상태")
    repeat_row = StatusRow("X11 키 길게 누르기 반복 (Auto Repeat)")
    status_sec.add_row(im_cfg_row)
    status_sec.add_row(im_run_row)
    status_sec.add_row(fcitx5_row)
    status_sec.add_row(opt_row)
    status_sec.add_row(repeat_row)

    # Section 2: XKB Hangul / Hanja / Menu key mapping
    xkb_sec = page.add_section("한영 / 한자 / Menu 키 매핑")
    ralt_switch = Switch(
        "오른쪽 Alt 키를 한영(Hangul) 키로 사용",
        tooltip="XKB 옵션 korean:ralt_hangul 적용 및 즉시 반영",
    )
    rctrl_switch = Switch(
        "오른쪽 Ctrl 키를 한자(Hanja) 키로 사용",
        tooltip="XKB 옵션 korean:rctrl_hanja 적용 및 즉시 반영",
    )
    menu_key_disable_switch = Switch(
        "오른쪽 Menu 키(▤ 우클릭 메뉴 키) 비활성화",
        tooltip="한영키 옆의 Menu 키(keycode 135)를 비활성화해 실수로 우클릭 메뉴가 뜨는 것을 방지합니다. (즉시 반영 및 로그인 시 자동 적용)",
    )
    key_repeat_guard_switch = Switch(
        "키 길게 누르기 연속 입력(백스페이스 등) 유지 및 로그인 자동 복구",
        tooltip="Chrome Remote Desktop(:0) 등이 X11 Auto Repeat를 꺼서 백스페이스 꾹 누르기가 안 되는 현상을 막고, 로그인 시 자동으로 xset r on을 적용합니다.",
    )
    menu_hangul_switch = Switch(
        "Cinnamon 앱 메뉴·실행창에서 한영키 활성화 (ibus-hangul 연동)",
        tooltip="Cinnamon 6.x 셸(앱 메뉴 검색창 등)이 내부 IBus로 한글을 입력할 수 있도록 ('ibus', 'hangul') 소스를 연결합니다.",
    )
    xkb_sec.add_row(ralt_switch)
    xkb_sec.add_row(rctrl_switch)
    xkb_sec.add_row(menu_key_disable_switch)
    xkb_sec.add_row(key_repeat_guard_switch)
    xkb_sec.add_row(menu_hangul_switch)

    repeat_fix_row = ActionRow(
        "키 반복 즉시 복구",
        "원격 데스크톱 접속 후 백스페이스 꾹 누르기가 멈췄을 때 즉시 X11 키 반복(xset r on)을 다시 켭니다.",
    )
    repeat_fix_btn = Gtk.Button(label="키 반복 즉시 복구")
    repeat_fix_btn.set_tooltip_text("xset r on 및 Cinnamon 키 반복 설정을 즉시 적용합니다.")
    repeat_fix_row.add_action(repeat_fix_btn)
    xkb_sec.add_row(repeat_fix_row)
    xkb_sec.add_note(
        "스위치를 변경하면 즉시 반영되며, XKB/GSettings 및 로그인 자동시작 설정에 저장되어 재부팅 후에도 유지됩니다."
    )

    # Section 3: Switching speed optimization
    opt_sec = page.add_section("한영 변환 속도 최적화 (지연·중복 트리거 제거)")

    single_trigger_switch = Switch(
        "단일 한영(Hangul) 트리거 키만 사용",
        tooltip="보조 트리거(Ctrl+Space 등) 중복 판별로 인한 오동작/지연을 줄입니다.",
    )
    single_trigger_switch.content_widget.set_active(True)
    opt_sec.add_row(single_trigger_switch)

    no_popup_switch = Switch(
        "전환 시 입력기 팝업 표시 끄기 (반응속도 향상)",
        tooltip="한영 전환마다 뜨는 플로팅 알림 렌더링 지연을 제거합니다.",
    )
    no_popup_switch.content_widget.set_active(True)
    opt_sec.add_row(no_popup_switch)

    share_row = SettingsWidget()
    share_label = Gtk.Label(label="창 간 한영 상태 공유 방식")
    share_label.set_xalign(0.0)
    share_combo = Gtk.ComboBoxText()
    share_combo.append("Program", "프로그램별 유지 (추천)")
    share_combo.append("No", "창마다 독립")
    share_combo.append("All", "전체 창 공유")
    share_combo.set_active_id("Program")
    share_combo.set_tooltip_text("창을 바꿀 때 한영 입력 상태를 유지할 범위를 선택합니다.")
    share_row.pack_start(share_label, False, False, 0)
    share_row.pack_end(share_combo, False, False, 0)
    opt_sec.add_row(share_row)

    opt_actions = ActionRow(
        "입력기 지연 최적화 적용",
        "기존 설정을 자동 백업한 뒤 fcitx5(및 fcitx4) 전환 지연 옵션을 최적화합니다.",
    )
    apply_opt_btn = Gtk.Button(label="최적화 적용")
    apply_opt_btn.set_tooltip_text("기존 설정을 .bak으로 백업한 뒤 fcitx5/fcitx4 전환 속도 최적화 설정을 저장합니다.")
    apply_opt_btn.get_style_context().add_class("suggested-action")
    restart_im_btn = Gtk.Button(label="입력기 재시작")
    restart_im_btn.set_tooltip_text("저장한 최적화 설정이 바로 반영되도록 실행 중인 입력기 데몬을 재시작합니다.")
    opt_actions.add_action(apply_opt_btn)
    opt_actions.add_action(restart_im_btn)
    opt_sec.add_row(opt_actions)

    # Section 4: fcitx5 installation & switching
    fcitx5_sec = page.add_section("fcitx5 + fcitx5-hangul 설치 및 전환")
    fcitx5_action_row = ActionRow(
        "fcitx5 한글 입력기 설치/전환",
        "Linux Mint 기본 fcitx4/IBus 대비 한영 전환 반응속도와 GTK4/Qt6/Electron 호환성을 개선합니다.",
    )
    install_fcitx5_btn = Gtk.Button(label="fcitx5 설치")
    install_fcitx5_btn.set_tooltip_text("관리자 권한(pkexec)으로 fcitx5, fcitx5-hangul 및 GTK/Qt 프론트엔드를 설치합니다.")
    switch_fcitx5_btn = Gtk.Button(label="기본 입력기로 전환")
    switch_fcitx5_btn.set_tooltip_text("im-config 기본 입력기를 fcitx5로 지정합니다. (재로그인 후 적용)")
    refresh_btn = Gtk.Button(label="상태 새로고침")
    refresh_btn.set_tooltip_text("현재 입력기 실행 상태와 XKB 설정을 다시 확인합니다.")
    fcitx5_action_row.add_action(install_fcitx5_btn)
    fcitx5_action_row.add_action(switch_fcitx5_btn)
    fcitx5_action_row.add_action(refresh_btn)
    fcitx5_sec.add_row(fcitx5_action_row)
    fcitx5_sec.add_note(
        "im-config로 기본 입력기를 fcitx5로 전환한 뒤 로그아웃 후 다시 로그인하면 완전히 적용됩니다."
    )

    page.pack_start(log, False, True, 0)

    # State sync guard to avoid firing XKB save while refreshing UI
    syncing = {"flag": False}

    def refresh_status(*_args) -> None:
        syncing["flag"] = True
        try:
            st = hangul.get_status()
            im_cfg_row.set_value(st.active_im_config)
            im_run_row.set_value(st.running_im)

            if st.fcitx5_installed and st.fcitx5_hangul_installed:
                fcitx5_row.set_value("<span foreground='#2ec27e'><b>설치됨</b></span>", markup=True)
                install_fcitx5_btn.set_label("fcitx5 재설치")
                switch_fcitx5_btn.set_sensitive(True)
            else:
                fcitx5_row.set_value("<span foreground='#e5a50a'>미설치</span>", markup=True)
                install_fcitx5_btn.set_label("fcitx5 설치")
                switch_fcitx5_btn.set_sensitive(False)

            opt_parts = []
            if st.fcitx5_optimized:
                opt_parts.append("fcitx5 최적화됨")
            if st.fcitx4_optimized:
                opt_parts.append("fcitx4 최적화됨")
            opt_row.set_value(", ".join(opt_parts) if opt_parts else "미적용")

            if st.key_repeat_x11_on is True:
                repeat_row.set_value("<span foreground='#2ec27e'><b>켜짐 (정상)</b></span>", markup=True)
            elif st.key_repeat_x11_on is False:
                repeat_row.set_value("<span foreground='#e01b24'><b>꺼짐 (꾹 누르기 불가)</b></span>", markup=True)
            else:
                repeat_row.set_value("확인 불가")

            ralt_switch.content_widget.set_active(st.ralt_hangul_enabled)
            rctrl_switch.content_widget.set_active(st.rctrl_hanja_enabled)
            menu_key_disable_switch.content_widget.set_active(st.menu_key_disabled)
            key_repeat_guard_switch.content_widget.set_active(st.key_repeat_guard_enabled)
            menu_hangul_switch.content_widget.set_active(st.cinnamon_menu_hangul_enabled)
            menu_hangul_switch.set_sensitive(st.ibus_hangul_installed)
        finally:
            syncing["flag"] = False

    def on_xkb_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = hangul.update_korean_xkb_keys(
            ralt_hangul=ralt_switch.content_widget.get_active(),
            rctrl_hanja=rctrl_switch.content_widget.get_active(),
            apply_now=True,
        )
        prefix = "[완료]" if ok else "[오류]"
        log.log_line(f"{prefix} {msg}")

    def on_menu_key_disable_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = hangul.set_menu_key_disabled(
            menu_key_disable_switch.content_widget.get_active(),
            apply_now=True,
        )
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def on_key_repeat_guard_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = hangul.set_key_repeat_guard(
            key_repeat_guard_switch.content_widget.get_active(),
            apply_now=True,
        )
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_repeat_fix_now(*_args) -> None:
        ok, msg = hangul.restore_key_repeat_now()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_status()

    def on_menu_hangul_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = hangul.set_cinnamon_menu_hangul(menu_hangul_switch.content_widget.get_active())
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def on_apply_optimize(*_args) -> None:
        single_trig = single_trigger_switch.content_widget.get_active()
        disable_popup = no_popup_switch.content_widget.get_active()
        share_state = share_combo.get_active_id() or "Program"

        ok5, logs5 = hangul.optimize_fcitx5_config(
            single_hangul_trigger=single_trig,
            disable_switch_popup=disable_popup,
            share_state=share_state,
        )
        for line in logs5:
            log.log_line(f"[fcitx5] {line}")

        ok4, logs4 = hangul.optimize_fcitx4_config(disable_switch_popup=disable_popup)
        for line in logs4:
            log.log_line(f"[fcitx4] {line}")

        if ok5 and ok4:
            log.log_line("[완료] 입력기 최적화 설정을 저장했습니다. '입력기 재시작'을 눌러 반영하세요.")
        refresh_status()

    def on_restart_im(*_args) -> None:
        ok, msg = hangul.restart_active_im()
        log.log_line(f"{'[완료]' if ok else '[안내]'} {msg}")
        refresh_status()

    def on_install_fcitx5(*_args) -> None:
        cmd = hangul.build_install_fcitx5_cmd()

        def _after_install(rc: int) -> None:
            if rc == 0:
                sw = hangul.switch_im_to_fcitx5()
                if sw.ok:
                    log.log_line("[완료] im-config 기본 입력기를 fcitx5로 자동 전환했습니다.")
                else:
                    log.log_line(f"[주의] im-config 자동 전환 실패: {sw.stderr.strip()}")
                profile_msg = hangul.ensure_fcitx5_profile()
                if profile_msg:
                    log.log_line(f"[fcitx5] {profile_msg}")
                ok, msg = hangul.restart_active_im()
                log.log_line(f"{'[완료]' if ok else '[안내]'} {msg}")
            refresh_status()

        log.run_command(
            cmd,
            task_name="fcitx5 + fcitx5-hangul 설치",
            on_complete=_after_install,
            disable_widgets=[install_fcitx5_btn, switch_fcitx5_btn, apply_opt_btn],
        )

    def on_switch_fcitx5(*_args) -> None:
        res = hangul.switch_im_to_fcitx5()
        if res.ok:
            profile_msg = hangul.ensure_fcitx5_profile()
            if profile_msg:
                log.log_line(f"[fcitx5] {profile_msg}")
            ok, msg = hangul.restart_active_im()
            log.log_line("[완료] im-config 기본 입력기를 fcitx5로 전환했습니다.")
            log.log_line(f"{'[완료]' if ok else '[안내]'} {msg} (이전 입력기가 IBus였다면 재로그인 권장)")
        else:
            log.log_line(f"[오류] 입력기 전환 실패: {res.stderr.strip()}")
        refresh_status()

    ralt_switch.content_widget.connect("notify::active", on_xkb_toggled)
    rctrl_switch.content_widget.connect("notify::active", on_xkb_toggled)
    menu_key_disable_switch.content_widget.connect("notify::active", on_menu_key_disable_toggled)
    key_repeat_guard_switch.content_widget.connect("notify::active", on_key_repeat_guard_toggled)
    repeat_fix_btn.connect("clicked", on_repeat_fix_now)
    menu_hangul_switch.content_widget.connect("notify::active", on_menu_hangul_toggled)
    apply_opt_btn.connect("clicked", on_apply_optimize)
    restart_im_btn.connect("clicked", on_restart_im)
    install_fcitx5_btn.connect("clicked", on_install_fcitx5)
    switch_fcitx5_btn.connect("clicked", on_switch_fcitx5)
    refresh_btn.connect("clicked", refresh_status)

    refresh_status()
    return page
