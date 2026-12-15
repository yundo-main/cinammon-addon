#!/usr/bin/env python3
"""Tab: Desktop CPU/Memory overlay controller and customization settings."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget, Switch

from .. import overlay
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_overlay_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "바탕화면에 실시간 CPU·메모리·배터리 상태와 미니 그래프를 반투명 위젯으로 표시합니다.",
            "• 드래그 이동: 오버레이 위젯을 마우스 왼쪽 버튼으로 끌어 원하는 위치에 놓으면 좌표가 자동 저장됩니다.\n"
            "• 우클릭 메뉴: 위젯 위에서 우클릭하면 위치 잠금, 항상 위에 표시 전환, 설정 열기, 닫기를 바로 실행할 수 있습니다.\n"
            "• 배터리 표시: 노트북 배터리가 감지되면 잔량(%), 충전/전원 상태, 예상 남은 시간을 자동 표시합니다.\n"
            "• '로그인 시 자동 실행'을 켜 두면 애드온 창을 닫거나 재부팅해도 바탕화면에 자동 표시됩니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("시스템 오버레이 로그", height=110)

    # Section 1: Running state & autostart
    ctrl_sec = page.add_section("바탕화면 오버레이 실행 제어")

    run_row = StatusRow("오버레이 상태")
    ctrl_sec.add_row(run_row)

    autostart_switch = Switch(
        "로그인 시 오버레이 자동 실행",
        tooltip="~/.config/autostart/cinammon-addon-overlay.desktop 파일을 생성해 부팅 후 자동으로 표시합니다.",
    )
    ctrl_sec.add_row(autostart_switch)

    ctrl_actions = ActionRow(
        "오버레이 제어",
        "설정을 변경한 뒤 '적용 및 시작(재시작)'을 누르면 바탕화면 위젯에 즉시 반영됩니다.",
    )
    start_btn = Gtk.Button(label="오버레이 시작")
    start_btn.set_tooltip_text("현재 설정을 저장하고 바탕화면 CPU·메모리 오버레이를 실행(또는 재시작)합니다.")
    start_btn.get_style_context().add_class("suggested-action")
    stop_btn = Gtk.Button(label="중지")
    stop_btn.set_tooltip_text("실행 중인 바탕화면 오버레이를 종료합니다.")
    stop_btn.get_style_context().add_class("destructive-action")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("오버레이 실행 여부와 저장된 설정을 다시 확인합니다.")

    ctrl_actions.add_action(start_btn)
    ctrl_actions.add_action(stop_btn)
    ctrl_actions.add_action(refresh_btn)
    ctrl_sec.add_row(ctrl_actions)

    # Section 2: Appearance & placement
    cfg_sec = page.add_section("표시 위치 · 투명도 · 항목 설정")

    pos_row = SettingsWidget()
    pos_lbl = Gtk.Label(label="표시 위치")
    pos_lbl.set_xalign(0.0)
    pos_combo = Gtk.ComboBoxText()
    for code, label in overlay.POSITION_CHOICES:
        pos_combo.append(code, label)
    pos_combo.set_tooltip_text("오버레이를 배치할 화면 모서리를 선택합니다. 드래그 이동 시 '직접 드래그한 위치'로 자동 저장됩니다.")
    pos_row.pack_start(pos_lbl, False, False, 0)
    pos_row.pack_end(pos_combo, False, False, 0)
    cfg_sec.add_row(pos_row)

    layer_row = SettingsWidget()
    layer_lbl = Gtk.Label(label="창 표시 방식")
    layer_lbl.set_xalign(0.0)
    layer_combo = Gtk.ComboBoxText()
    for code, label in overlay.LAYER_CHOICES:
        layer_combo.append(code, label)
    layer_combo.set_tooltip_text("바탕화면 위 고정(다른 창 아래) 또는 모든 창 위에 항상 표시 중 선택합니다.")
    layer_row.pack_start(layer_lbl, False, False, 0)
    layer_row.pack_end(layer_combo, False, False, 0)
    cfg_sec.add_row(layer_row)

    opacity_row = SettingsWidget()
    opacity_lbl = Gtk.Label(label="배경 불투명도 (%)")
    opacity_lbl.set_xalign(0.0)
    opacity_spin = Gtk.SpinButton.new_with_range(20, 95, 5)
    opacity_spin.set_tooltip_text("값이 작을수록 배경이 더 투명해집니다 (기본 78%).")
    opacity_row.pack_start(opacity_lbl, False, False, 0)
    opacity_row.pack_end(opacity_spin, False, False, 0)
    cfg_sec.add_row(opacity_row)

    interval_row = SettingsWidget()
    interval_lbl = Gtk.Label(label="갱신 주기 (초)")
    interval_lbl.set_xalign(0.0)
    interval_spin = Gtk.SpinButton.new_with_range(0.5, 5.0, 0.5)
    interval_spin.set_digits(1)
    interval_spin.set_tooltip_text("CPU·메모리 수치를 갱신하는 간격입니다 (기본 1.0초).")
    interval_row.pack_start(interval_lbl, False, False, 0)
    interval_row.pack_end(interval_spin, False, False, 0)
    cfg_sec.add_row(interval_row)

    cpu_sw = Switch("CPU 사용률 및 미니 그래프 표시", tooltip="/proc/stat 기반 실시간 CPU 사용률 표시")
    mem_sw = Switch("메모리 사용률 (GB / %) 표시", tooltip="/proc/meminfo 기반 사용량/전체 용량 및 비율 표시")
    temp_sw = Switch("CPU 온도 (°C) 표시", tooltip="센서가 감지되면 헤더 우측에 CPU 온도를 표시합니다.")
    disk_sw = Switch("루트 디스크(/) 사용률 표시", tooltip="시스템 루트 파티션(/)의 용량 및 사용률을 표시합니다.")
    bat_sw = Switch("배터리 상태 (잔량 % · 충전 상태) 표시", tooltip="노트북 배터리가 감지되면 잔량(%), 충전/전원 상태, 예상 남은 시간을 표시합니다.")
    lock_sw = Switch("위치 잠금 (실수로 드래그 이동 방지)", tooltip="켜면 마우스 드래그로 위젯 위치가 바뀌지 않습니다.")

    cfg_sec.add_row(cpu_sw)
    cfg_sec.add_row(mem_sw)
    cfg_sec.add_row(temp_sw)
    cfg_sec.add_row(disk_sw)
    cfg_sec.add_row(bat_sw)
    cfg_sec.add_row(lock_sw)

    apply_row = ActionRow("설정 저장 및 반영", "변경된 옵션을 저장하고 실행 중인 오버레이에 즉시 반영합니다.")
    apply_btn = Gtk.Button(label="설정 저장 및 적용")
    apply_btn.set_tooltip_text("설정을 overlay.json에 저장하고 오버레이가 실행 중이면 재시작해 반영합니다.")
    apply_btn.get_style_context().add_class("suggested-action")
    apply_row.add_action(apply_btn)
    cfg_sec.add_row(apply_row)

    page.pack_start(log, False, True, 0)

    syncing = {"flag": False}

    def read_form_config() -> overlay.OverlayConfig:
        base = overlay.load_config()
        base.position = pos_combo.get_active_id() or "top-right"
        base.layer = layer_combo.get_active_id() or "desktop"
        base.opacity_pct = int(opacity_spin.get_value())
        base.interval_sec = round(float(interval_spin.get_value()), 1)
        base.show_cpu = cpu_sw.content_widget.get_active()
        base.show_memory = mem_sw.content_widget.get_active()
        base.show_temp = temp_sw.content_widget.get_active()
        base.show_disk = disk_sw.content_widget.get_active()
        base.show_battery = bat_sw.content_widget.get_active()
        base.locked = lock_sw.content_widget.get_active()
        return base

    def refresh_status(*_args) -> None:
        syncing["flag"] = True
        try:
            st = overlay.get_status()
            if st.running and st.pid:
                run_row.set_value(f"<span foreground='#2ec27e'><b>실행 중 (PID {st.pid})</b></span>", markup=True)
                start_btn.set_label("오버레이 재시작")
                stop_btn.set_sensitive(True)
            else:
                run_row.set_value("<span foreground='#888888'>중지됨</span>", markup=True)
                start_btn.set_label("오버레이 시작")
                stop_btn.set_sensitive(False)

            autostart_switch.content_widget.set_active(st.autostart_enabled)

            c = st.config
            pos_combo.set_active_id(c.position)
            layer_combo.set_active_id(c.layer)
            opacity_spin.set_value(c.opacity_pct)
            interval_spin.set_value(c.interval_sec)
            cpu_sw.content_widget.set_active(c.show_cpu)
            mem_sw.content_widget.set_active(c.show_memory)
            temp_sw.content_widget.set_active(c.show_temp)
            disk_sw.content_widget.set_active(c.show_disk)
            bat_sw.content_widget.set_active(c.show_battery)
            lock_sw.content_widget.set_active(c.locked)
        finally:
            syncing["flag"] = False

    def on_autostart_toggled(*_args) -> None:
        if syncing["flag"]:
            return
        ok, msg = overlay.set_autostart(autostart_switch.content_widget.get_active())
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")

    def on_start(*_args) -> None:
        overlay.save_config(read_form_config())
        ok, msg = overlay.start_overlay()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        GLib.timeout_add(450, lambda: (refresh_status(), False)[1])

    def on_stop(*_args) -> None:
        ok, msg = overlay.stop_overlay()
        log.log_line(f"{'[완료]' if ok else '[오류]'} {msg}")
        GLib.timeout_add(300, lambda: (refresh_status(), False)[1])

    def on_apply(*_args) -> None:
        cfg = read_form_config()
        if not (cfg.show_cpu or cfg.show_memory or cfg.show_disk or cfg.show_battery):
            cfg.show_cpu = True
            cfg.show_memory = True
            log.log_line("[안내] 최소 1개 항목이 필요해 CPU·메모리 표시를 유지했습니다.")
        overlay.save_config(cfg)
        if overlay.get_running_pid() is not None:
            ok, msg = overlay.start_overlay()
            log.log_line(f"{'[완료]' if ok else '[오류]'} 설정 저장 후 재시작 — {msg}")
            GLib.timeout_add(450, lambda: (refresh_status(), False)[1])
        else:
            log.log_line("[완료] 오버레이 설정을 저장했습니다. '오버레이 시작'을 눌러 실행하세요.")
            refresh_status()

    autostart_switch.content_widget.connect("notify::active", on_autostart_toggled)
    start_btn.connect("clicked", on_start)
    stop_btn.connect("clicked", on_stop)
    apply_btn.connect("clicked", on_apply)
    refresh_btn.connect("clicked", refresh_status)

    refresh_status()
    return page
