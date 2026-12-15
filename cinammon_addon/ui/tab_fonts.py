#!/usr/bin/env python3
"""Tab 7: Korean & developer font installer and Cinnamon system font presets."""

from __future__ import annotations

import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget

from .. import fonts
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_fonts_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "한글·개발용 폰트 설치, 로컬 폰트 추가, Cinnamon 시스템 폰트 프리셋 적용을 지원합니다.",
            "• 권장 순서: 아래 목록에서 원하는 폰트(예: Pretendard, D2Coding)를 먼저 설치한 뒤 상단 '프리셋 적용'을 누르세요.\n"
            "• Pretendard·D2Coding은 GitHub 공식 릴리스에서 관리자 권한 없이 ~/.local/share/fonts에 설치됩니다.\n"
            "• 팁: 이미 실행 중인 IDE나 브라우저는 새 폰트를 인식하도록 재시작해야 반영됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("폰트 설치·적용 로그", height=130)

    # Section 1: Cinnamon System Font Presets
    preset_sec = page.add_section("Cinnamon 시스템 폰트 프리셋")

    cur_ui_row = StatusRow("현재 기본 UI 폰트")
    cur_mono_row = StatusRow("현재 고정폭(코딩) 폰트")
    preset_sec.add_row(cur_ui_row)
    preset_sec.add_row(cur_mono_row)

    preview_row = SettingsWidget()
    preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    preview_ui_lbl = Gtk.Label()
    preview_ui_lbl.set_xalign(0.0)
    preview_mono_lbl = Gtk.Label()
    preview_mono_lbl.set_xalign(0.0)
    preview_box.pack_start(preview_ui_lbl, False, False, 0)
    preview_box.pack_start(preview_mono_lbl, False, False, 0)
    preview_row.pack_start(preview_box, True, True, 0)
    preset_sec.add_row(preview_row)

    preset_row = SettingsWidget()
    preset_lbl = Gtk.Label(label="한글·개발 추천 프리셋")
    preset_lbl.set_xalign(0.0)
    preset_combo = Gtk.ComboBoxText()
    for preset in fonts.FONT_PRESETS:
        preset_combo.append(preset.key, preset.label)
    preset_combo.set_active_id("pretendard_d2")

    size_spin = Gtk.SpinButton.new_with_range(8, 18, 1)
    size_spin.set_value(10)
    size_spin.set_tooltip_text("폰트 크기 (pt)")

    apply_preset_btn = Gtk.Button(label="프리셋 적용")
    apply_preset_btn.set_tooltip_text("선택한 프리셋과 크기를 Cinnamon 기본 UI·문서·창 제목·고정폭 폰트에 일괄 적용합니다.")
    apply_preset_btn.get_style_context().add_class("suggested-action")

    preset_ctrl = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    preset_ctrl.pack_start(preset_combo, True, True, 0)
    preset_ctrl.pack_start(size_spin, False, False, 0)
    preset_ctrl.pack_start(apply_preset_btn, False, False, 0)

    preset_row.pack_start(preset_lbl, False, False, 0)
    preset_row.pack_end(preset_ctrl, True, True, 0)
    preset_sec.add_row(preset_row)

    # Section 2: Recommended Korean & Developer Fonts
    catalog_sec = page.add_section("추천 한글·개발용 폰트 설치")
    all_buttons: list[Gtk.Button] = []
    font_updaters: list = []

    def refresh_all(*_args) -> None:
        sys_fonts = fonts.get_system_fonts()
        cur_ui_row.set_value(sys_fonts.ui_font)
        cur_mono_row.set_value(sys_fonts.monospace_font)

        esc_ui = GLib.markup_escape_text(sys_fonts.ui_font)
        esc_mono = GLib.markup_escape_text(sys_fonts.monospace_font)
        preview_ui_lbl.set_markup(
            f'<span font_desc="{esc_ui}">UI 미리보기: 다람쥐 헌 쳇바퀴에 타고파 — Cinnamon 12345</span>'
        )
        preview_mono_lbl.set_markup(
            f'<span font_desc="{esc_mono}">코딩 미리보기: def hangul(): return "0O1lI != === =>"</span>'
        )

        for fn in font_updaters:
            fn()

    for spec in fonts.FONT_SPECS:
        row = ActionRow(spec.display_name, spec.description)
        badge = Gtk.Label()
        badge.set_width_chars(14)
        badge.set_xalign(1.0)
        install_btn = Gtk.Button(label="설치")
        remove_btn = Gtk.Button(label="제거")
        remove_btn.get_style_context().add_class("destructive-action")

        row.add_action(badge)
        row.add_action(install_btn)
        row.add_action(remove_btn)
        catalog_sec.add_row(row)

        all_buttons.extend([install_btn, remove_btn])

        def make_font_handlers(
            fspec: fonts.FontSpec = spec,
            f_badge: Gtk.Label = badge,
            i_btn: Gtk.Button = install_btn,
            r_btn: Gtk.Button = remove_btn,
        ) -> None:
            def refresh_one() -> None:
                st = fonts.get_font_status(fspec.key)
                if st.installed:
                    f_badge.set_markup(f"<span foreground='#2ec27e'><b>설치됨</b></span>")
                    i_btn.set_label("재설치")
                    r_btn.set_sensitive(True)
                else:
                    f_badge.set_markup("<span foreground='#888888'>미설치</span>")
                    i_btn.set_label("설치")
                    r_btn.set_sensitive(False)

            def on_install(*_args) -> None:
                if fspec.source_type == "apt":
                    log.run_command(
                        fonts.build_install_apt_font_cmd(fspec.key),
                        task_name=f"{fspec.display_name} 설치",
                        on_complete=lambda _rc: refresh_all(),
                        disable_widgets=all_buttons,
                    )
                    return

                for b in all_buttons:
                    b.set_sensitive(False)
                log.set_busy(True, f"{fspec.display_name} 다운로드 및 설치 중...")
                log.log_line(f"\n=== {fspec.display_name} 설치 시작 ===")

                def _worker() -> None:
                    ok, msg = fonts.install_github_font(
                        fspec.key,
                        on_log=lambda line: GLib.idle_add(log.log_line, line),
                    )

                    def _done() -> bool:
                        for b in all_buttons:
                            b.set_sensitive(True)
                        log.set_busy(False, "폰트 설치 완료" if ok else "폰트 설치 실패")
                        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
                        refresh_all()
                        return False

                    GLib.idle_add(_done)

                threading.Thread(target=_worker, daemon=True).start()

            def on_remove(*_args) -> None:
                if fspec.source_type == "apt":
                    log.run_command(
                        fonts.build_remove_apt_font_cmd(fspec.key),
                        task_name=f"{fspec.display_name} 제거",
                        on_complete=lambda _rc: refresh_all(),
                        disable_widgets=all_buttons,
                    )
                    return

                ok, msg = fonts.remove_github_font(fspec.key)
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
                refresh_all()

            i_btn.connect("clicked", on_install)
            r_btn.connect("clicked", on_remove)
            font_updaters.append(refresh_one)

        make_font_handlers()

    # Section 3: Local Font Import & Cache Tools
    local_sec = page.add_section("로컬 폰트 파일 설치 및 캐시 관리")

    local_row = ActionRow(
        "로컬 폰트 파일 / 압축파일 / 폴더 설치",
        ".ttf, .otf, .ttc, .zip 또는 폴더를 ~/.local/share/fonts/Custom에 설치하고 캐시를 갱신합니다.",
    )
    pick_file_btn = Gtk.Button(label="파일 선택")
    pick_file_btn.set_tooltip_text("로컬 .ttf, .otf, .ttc 또는 .zip 폰트 파일을 선택해 설치합니다.")
    pick_dir_btn = Gtk.Button(label="폴더 선택")
    pick_dir_btn.set_tooltip_text("폰트 파일이 들어 있는 폴더를 통째로 복사해 설치합니다.")
    cache_btn = Gtk.Button(label="캐시 갱신")
    cache_btn.set_tooltip_text("fc-cache -fv를 실행해 시스템 폰트 목록 캐시를 강제 갱신합니다.")
    open_dir_btn = Gtk.Button(label="폰트 폴더 열기")
    open_dir_btn.set_tooltip_text("사용자 폰트 설치 폴더(~/.local/share/fonts)를 파일 탐색기로 엽니다.")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("설치된 폰트 목록과 현재 시스템 폰트 상태를 다시 확인합니다.")

    local_row.add_action(pick_file_btn)
    local_row.add_action(pick_dir_btn)
    local_row.add_action(cache_btn)
    local_row.add_action(open_dir_btn)
    local_row.add_action(refresh_btn)
    local_sec.add_row(local_row)

    page.pack_start(log, False, True, 0)

    def on_apply_preset(*_args) -> None:
        key = preset_combo.get_active_id() or "pretendard_d2"
        size = int(size_spin.get_value())
        preset = next((p for p in fonts.FONT_PRESETS if p.key == key), None)
        if preset:
            missing = [
                fonts.FONT_SPECS_BY_KEY[fk].display_name
                for fk in preset.required_fonts
                if not fonts.get_font_status(fk).installed
            ]
            if missing:
                log.log_line(
                    f"[안내] 프리셋에 포함된 일부 폰트가 아직 설치되지 않았습니다: {', '.join(missing)} "
                    "(먼저 위 목록에서 설치하면 정확히 적용됩니다.)"
                )
        ok, msg = fonts.apply_font_preset(key, size=size)
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_all()

    def choose_local_font(action: Gtk.FileChooserAction, title: str) -> None:
        toplevel = page.get_toplevel()
        parent = toplevel if isinstance(toplevel, Gtk.Window) else None
        dialog = Gtk.FileChooserDialog(
            title=title,
            transient_for=parent,
            action=action,
            buttons=("취소", Gtk.ResponseType.CANCEL, "설치", Gtk.ResponseType.ACCEPT),
        )
        if action == Gtk.FileChooserAction.OPEN:
            flt = Gtk.FileFilter()
            flt.set_name("폰트 파일 (.ttf, .otf, .ttc, .zip)")
            for pattern in ("*.ttf", "*.otf", "*.ttc", "*.zip", "*.TTF", "*.OTF"):
                flt.add_pattern(pattern)
            dialog.add_filter(flt)

        if dialog.run() == Gtk.ResponseType.ACCEPT:
            chosen = dialog.get_filename()
            dialog.destroy()
            if chosen:
                ok, msg = fonts.install_local_font(Path(chosen))
                log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
                refresh_all()
        else:
            dialog.destroy()

    def on_rebuild_cache(*_args) -> None:
        ok, msg = fonts.rebuild_font_cache()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        refresh_all()

    def on_open_dir(*_args) -> None:
        if fonts.open_user_fonts_folder():
            log.log_line(f"[완료] 폰트 폴더를 열었습니다: {fonts.USER_FONTS_DIR}")
        else:
            log.log_line("[오류] 파일 관리자를 실행하지 못했습니다.")

    apply_preset_btn.connect("clicked", on_apply_preset)
    pick_file_btn.connect(
        "clicked",
        lambda *_: choose_local_font(Gtk.FileChooserAction.OPEN, "설치할 폰트 파일 선택"),
    )
    pick_dir_btn.connect(
        "clicked",
        lambda *_: choose_local_font(Gtk.FileChooserAction.SELECT_FOLDER, "설치할 폰트 폴더 선택"),
    )
    cache_btn.connect("clicked", on_rebuild_cache)
    open_dir_btn.connect("clicked", on_open_dir)
    refresh_btn.connect("clicked", refresh_all)

    refresh_all()
    return page
