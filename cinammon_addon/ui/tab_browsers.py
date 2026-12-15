#!/usr/bin/env python3
"""Tab 2: Google Chrome & Naver Whale installation and updates."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
from xapp.GSettingsWidgets import SettingsPage

from .. import browsers
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_browsers_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "Google Chrome과 Naver Whale 공식 안정화 버전을 설치·업데이트·제거합니다.",
            "• 설치: 각 제조사 공식 .deb 패키지를 내려받아 설치하며 공식 APT 저장소도 함께 등록됩니다.\n"
            "• 업데이트: 저장소의 최신 후보 버전을 확인해 해당 브라우저만 빠르게 업그레이드합니다.\n"
            "• 설치·업데이트·제거 시 관리자 비밀번호(pkexec) 입력이 필요합니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("브라우저 설치·업데이트 로그", height=150)
    all_buttons: list[Gtk.Button] = []
    updaters: list = []

    for key in ("chrome", "whale"):
        spec = browsers.BROWSERS[key]
        sec = page.add_section(spec.display_name)

        status_row = StatusRow("설치 상태")
        ver_row = StatusRow("설치된 버전")
        cand_row = StatusRow("저장소 최신 후보 버전")
        sec.add_row(status_row)
        sec.add_row(ver_row)
        sec.add_row(cand_row)

        action_row = ActionRow("패키지 관리", spec.description)
        install_btn = Gtk.Button(label="설치")
        install_btn.set_tooltip_text(f"{spec.display_name} 공식 .deb 패키지를 다운로드하여 설치합니다.")
        install_btn.get_style_context().add_class("suggested-action")
        update_btn = Gtk.Button(label="업데이트")
        update_btn.set_tooltip_text(f"APT 저장소를 갱신하고 {spec.display_name}만 최신 버전으로 업데이트합니다.")
        remove_btn = Gtk.Button(label="제거")
        remove_btn.set_tooltip_text(f"{spec.display_name} 패키지를 제거합니다. (사용자 프로필 데이터는 유지됨)")
        remove_btn.get_style_context().add_class("destructive-action")

        action_row.add_action(install_btn)
        action_row.add_action(update_btn)
        action_row.add_action(remove_btn)
        sec.add_row(action_row)

        all_buttons.extend([install_btn, update_btn, remove_btn])

        def make_handlers(
            bkey: str = key,
            bspec: browsers.BrowserSpec = spec,
            s_row: StatusRow = status_row,
            v_row: StatusRow = ver_row,
            c_row: StatusRow = cand_row,
            i_btn: Gtk.Button = install_btn,
            u_btn: Gtk.Button = update_btn,
            r_btn: Gtk.Button = remove_btn,
        ) -> None:
            def refresh() -> None:
                st = browsers.get_browser_status(bkey)
                if st.installed:
                    if st.update_available:
                        s_row.set_value("<span foreground='#e5a50a'><b>업데이트 가능</b></span>", markup=True)
                    else:
                        s_row.set_value("<span foreground='#2ec27e'><b>설치됨 (최신)</b></span>", markup=True)
                    v_row.set_value(st.installed_version or "-")
                    i_btn.set_label("재설치")
                    u_btn.set_sensitive(True)
                    r_btn.set_sensitive(True)
                else:
                    s_row.set_value("<span foreground='#888888'>미설치</span>", markup=True)
                    v_row.set_value("-")
                    i_btn.set_label("설치")
                    u_btn.set_sensitive(False)
                    r_btn.set_sensitive(False)

                c_row.set_value(st.candidate_version or "저장소 미등록 (설치 시 자동 등록)")

            def refresh_all(_rc: int = 0) -> None:
                for fn in updaters:
                    fn()

            i_btn.connect(
                "clicked",
                lambda *_: log.run_command(
                    browsers.build_install_cmd(bkey),
                    task_name=f"{bspec.display_name} 설치",
                    on_complete=refresh_all,
                    disable_widgets=all_buttons,
                ),
            )
            u_btn.connect(
                "clicked",
                lambda *_: log.run_command(
                    browsers.build_update_cmd(bkey),
                    task_name=f"{bspec.display_name} 업데이트",
                    on_complete=refresh_all,
                    disable_widgets=all_buttons,
                ),
            )
            r_btn.connect(
                "clicked",
                lambda *_: log.run_command(
                    browsers.build_remove_cmd(bkey),
                    task_name=f"{bspec.display_name} 제거",
                    on_complete=refresh_all,
                    disable_widgets=all_buttons,
                ),
            )
            updaters.append(refresh)

        make_handlers()

    refresh_row = ActionRow(
        "버전 정보 새로고침",
        "dpkg 및 APT 캐시에서 현재 설치 상태와 후보 버전을 다시 조회합니다.",
    )
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.connect("clicked", lambda *_: [fn() for fn in updaters])
    refresh_row.add_action(refresh_btn)

    util_sec = page.add_section("도구")
    util_sec.add_row(refresh_row)

    page.pack_start(log, False, True, 0)

    for fn in updaters:
        fn()

    return page
