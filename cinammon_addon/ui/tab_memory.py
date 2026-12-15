#!/usr/bin/env python3
"""Tab: Linux memory optimization (cache/swap cleanup, sysctl tuning, ZRAM, top consumers)."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango
from xapp.GSettingsWidgets import SettingsPage, SettingsWidget

from .. import memory_opt
from .widgets import ActionRow, HelpBanner, LogConsole, StatusRow


def build_memory_tab() -> SettingsPage:
    page = SettingsPage()
    page.pack_start(
        HelpBanner(
            "실시간 메모리·스왑 현황 확인, 즉시 캐시/스왑 정리, 커널 swappiness 튜닝, ZRAM 압축 스왑을 제공합니다.",
            "• 페이지 캐시 정리: 디스크 동기화 후 Linux 파일 캐시를 안전하게 비워 여유 메모리를 확보합니다.\n"
            "• 스왑 회수: 디스크 스왑에 밀린 메모리를 RAM으로 되돌려 버벅임을 줄입니다(여유 RAM 충분 시에만 실행).\n"
            "• swappiness(추천 10): 기본값 60보다 낮추면 디스크 스왑 대신 빠른 RAM을 최대한 우선 사용합니다.\n"
            "• ZRAM(zstd): RAM 일부를 고속 압축 스왑으로 활용해 8GB~16GB PC에서 브라우저·IDE 체감 여유를 크게 늘립니다.",
        ),
        False,
        True,
        0,
    )
    log = LogConsole("메모리 최적화 로그", height=120)

    # Section 1: Live Memory & Swap Status
    status_sec = page.add_section("현재 메모리 및 스왑 상태")
    ram_row = StatusRow("RAM 사용량")
    cache_row = StatusRow("페이지 캐시 / 버퍼")
    swap_row = StatusRow("스왑(Swap) 사용량")
    sysctl_row = StatusRow("커널 파라미터 (swappiness / vfs)")
    zram_row = StatusRow("ZRAM 압축 스왑")
    status_sec.add_row(ram_row)
    status_sec.add_row(cache_row)
    status_sec.add_row(swap_row)
    status_sec.add_row(sysctl_row)
    status_sec.add_row(zram_row)

    # Section 2: One-click Immediate Cleanup
    clean_sec = page.add_section("즉시 메모리 정리")
    clean_row = ActionRow(
        "캐시 및 스왑 정리",
        "실행 중인 프로그램을 종료하지 않고 Linux 커널 캐시와 스왑을 안전하게 정리합니다.",
    )
    drop_cache_btn = Gtk.Button(label="페이지 캐시 정리")
    drop_cache_btn.set_tooltip_text("sync 후 /proc/sys/vm/drop_caches=3으로 페이지·dentry·inode 캐시를 안전하게 비웁니다.")
    drop_cache_btn.get_style_context().add_class("suggested-action")
    flush_swap_btn = Gtk.Button(label="스왑 → RAM 회수")
    flush_swap_btn.set_tooltip_text("여유 RAM이 충분할 때만 swapoff/swapon으로 스왑에 밀린 메모리를 RAM으로 회수합니다.")
    refresh_btn = Gtk.Button(label="새로고침")
    refresh_btn.set_tooltip_text("현재 메모리·스왑 수치와 상위 프로세스 목록을 다시 불러옵니다.")

    clean_row.add_action(drop_cache_btn)
    clean_row.add_action(flush_swap_btn)
    clean_row.add_action(refresh_btn)
    clean_sec.add_row(clean_row)

    # Section 3: Persistent Kernel Tuning (sysctl) & ZRAM
    tune_sec = page.add_section("영구 커널 튜닝 (sysctl) 및 ZRAM")

    swap_spin_row = SettingsWidget()
    swap_lbl = Gtk.Label(label="vm.swappiness (데스크톱 추천: 10, 기본: 60)")
    swap_lbl.set_xalign(0.0)
    swappiness_spin = Gtk.SpinButton.new_with_range(0, 100, 5)
    swappiness_spin.set_value(10)
    swappiness_spin.set_tooltip_text("값이 낮을수록 디스크 스왑을 덜 쓰고 RAM을 우선 유지합니다 (추천: 10).")
    swap_spin_row.pack_start(swap_lbl, False, False, 0)
    swap_spin_row.pack_end(swappiness_spin, False, False, 0)
    tune_sec.add_row(swap_spin_row)

    vfs_spin_row = SettingsWidget()
    vfs_lbl = Gtk.Label(label="vm.vfs_cache_pressure (추천: 50, 기본: 100)")
    vfs_lbl.set_xalign(0.0)
    vfs_spin = Gtk.SpinButton.new_with_range(10, 200, 10)
    vfs_spin.set_value(50)
    vfs_spin.set_tooltip_text("값이 낮을수록 파일·디렉터리 메타데이터 캐시를 더 오래 유지해 탐색 속도가 빨라집니다 (추천: 50).")
    vfs_spin_row.pack_start(vfs_lbl, False, False, 0)
    vfs_spin_row.pack_end(vfs_spin, False, False, 0)
    tune_sec.add_row(vfs_spin_row)

    sysctl_actions = ActionRow(
        "커널 파라미터 적용",
        "/etc/sysctl.d/99-cinammon-addon-memory.conf에 저장해 재부팅 후에도 유지합니다.",
    )
    preset_desktop_btn = Gtk.Button(label="추천값(10/50) 채우기")
    preset_desktop_btn.set_tooltip_text("데스크톱 최적화 추천값(swappiness=10, vfs_cache_pressure=50)을 입력합니다.")
    apply_sysctl_btn = Gtk.Button(label="커널 설정 적용")
    apply_sysctl_btn.set_tooltip_text("관리자 권한(pkexec)으로 커널 메모리 설정을 즉시 적용하고 영구 저장합니다.")
    apply_sysctl_btn.get_style_context().add_class("suggested-action")
    reset_sysctl_btn = Gtk.Button(label="기본값 복원")
    reset_sysctl_btn.set_tooltip_text("커스텀 sysctl 파일을 삭제하고 기본값(60 / 100)으로 되돌립니다.")
    sysctl_actions.add_action(preset_desktop_btn)
    sysctl_actions.add_action(apply_sysctl_btn)
    sysctl_actions.add_action(reset_sysctl_btn)
    tune_sec.add_row(sysctl_actions)

    zram_pct_row = SettingsWidget()
    zram_lbl = Gtk.Label(label="ZRAM 압축 스왑 크기 (전체 RAM 대비 %)")
    zram_lbl.set_xalign(0.0)
    zram_spin = Gtk.SpinButton.new_with_range(10, 100, 10)
    zram_spin.set_value(50)
    zram_spin.set_tooltip_text("zstd 고속 압축 스왑에 할당할 RAM 비율입니다 (8GB PC 기준 50% 추천).")
    zram_pct_row.pack_start(zram_lbl, False, False, 0)
    zram_pct_row.pack_end(zram_spin, False, False, 0)
    tune_sec.add_row(zram_pct_row)

    zram_actions = ActionRow(
        "ZRAM 압축 스왑 관리 (zram-tools)",
        "디스크 스왑보다 훨씬 빠른 메모리 압축 스왑(zstd, 우선순위 100)을 활성화합니다.",
    )
    enable_zram_btn = Gtk.Button(label="ZRAM 설치·활성화")
    enable_zram_btn.set_tooltip_text("zram-tools를 설치하고 zstd 압축 스왑을 즉시 활성화합니다.")
    enable_zram_btn.get_style_context().add_class("suggested-action")
    disable_zram_btn = Gtk.Button(label="ZRAM 끄기")
    disable_zram_btn.set_tooltip_text("zramswap 서비스를 중지하고 자동 실행을 해제합니다.")
    disable_zram_btn.get_style_context().add_class("destructive-action")
    zram_actions.add_action(enable_zram_btn)
    zram_actions.add_action(disable_zram_btn)
    tune_sec.add_row(zram_actions)

    # Section 4: Top memory-consuming processes
    top_sec = page.add_section("메모리 사용량 상위 프로세스 (TOP 8)")
    store = Gtk.ListStore(str, str, str, str)  # pid, name, rss_mb, pct
    tree = Gtk.TreeView(model=store)
    tree.set_headers_visible(True)
    tree.set_rules_hint(True)

    for idx, (title, expand) in enumerate(
        [("PID", False), ("프로세스", True), ("사용량 (MB)", False), ("비율 (%)", False)]
    ):
        renderer = Gtk.CellRendererText()
        if expand:
            renderer.set_property("ellipsize", Pango.EllipsizeMode.END)
        col = Gtk.TreeViewColumn(title, renderer, text=idx)
        col.set_resizable(True)
        col.set_expand(expand)
        tree.append_column(col)

    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    scroller.set_min_content_height(155)
    scroller.set_shadow_type(Gtk.ShadowType.IN)
    scroller.add(tree)

    tree_row = SettingsWidget()
    tree_row.pack_start(scroller, True, True, 0)
    top_sec.add_row(tree_row)

    page.pack_start(log, False, True, 0)

    busy_buttons = [
        drop_cache_btn,
        flush_swap_btn,
        apply_sysctl_btn,
        reset_sysctl_btn,
        enable_zram_btn,
        disable_zram_btn,
    ]

    def refresh_status(*_args) -> None:
        st = memory_opt.get_status()
        ram_color = "#e01b24" if st.mem_used_pct >= 85 else "#e5a50a" if st.mem_used_pct >= 65 else "#2ec27e"
        ram_row.set_value(
            f"<span foreground='{ram_color}'><b>{st.mem_used_gb:.2f} / {st.mem_total_gb:.2f} GB ({st.mem_used_pct:.1f}%)</b></span>"
            f"  (여유 {st.mem_avail_gb:.2f} GB)",
            markup=True,
        )
        cache_row.set_value(f"{st.mem_cached_gb:.2f} GB")

        if st.swap_total_gb > 0:
            swap_row.set_value(f"{st.swap_used_gb:.2f} / {st.swap_total_gb:.2f} GB ({st.swap_used_pct:.1f}%)")
        else:
            swap_row.set_value("스왑 없음")

        sysctl_tag = " (커스텀 적용)" if st.custom_sysctl_exists else " (시스템 기본)"
        sysctl_row.set_value(f"swappiness={st.swappiness} / vfs_cache_pressure={st.vfs_cache_pressure}{sysctl_tag}")
        swappiness_spin.set_value(st.swappiness)
        vfs_spin.set_value(st.vfs_cache_pressure)

        if st.zram_active:
            zram_row.set_value(f"<span foreground='#2ec27e'><b>{st.zram_summary}</b></span>", markup=True)
            enable_zram_btn.set_label("ZRAM 설정 재적용")
            disable_zram_btn.set_sensitive(True)
        else:
            zram_row.set_value("<span foreground='#888888'>비활성</span>", markup=True)
            enable_zram_btn.set_label("ZRAM 설치·활성화")
            disable_zram_btn.set_sensitive(False)

        can_flush, _ = memory_opt.can_safely_flush_swap(st)
        flush_swap_btn.set_sensitive(can_flush)

        store.clear()
        for proc in memory_opt.list_top_memory_processes(limit=8):
            store.append([str(proc.pid), proc.name, f"{proc.rss_mb:.1f} MB", f"{proc.mem_pct:.1f}%"])

    def on_drop_caches(*_args) -> None:
        before = memory_opt.get_status()

        def _after(rc: int) -> None:
            after = memory_opt.get_status()
            if rc == 0:
                delta_mb = (after.mem_avail_gb - before.mem_avail_gb) * 1024.0
                log.log_line(
                    f"[결과] 여유 RAM 변화: {before.mem_avail_gb:.2f} GB → {after.mem_avail_gb:.2f} GB "
                    f"({delta_mb:+.0f} MB)"
                )
            refresh_status()

        log.run_command(
            memory_opt.build_drop_caches_cmd(),
            task_name="페이지 캐시 정리",
            on_complete=_after,
            disable_widgets=busy_buttons,
        )

    def on_flush_swap(*_args) -> None:
        ok_check, reason = memory_opt.can_safely_flush_swap()
        if not ok_check:
            log.log_line(f"[안내] {reason}")
            return
        log.run_command(
            memory_opt.build_flush_swap_cmd(),
            task_name="스왑 메모리 RAM 회수",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_apply_sysctl(*_args) -> None:
        cmd = memory_opt.build_apply_sysctl_cmd(
            swappiness=int(swappiness_spin.get_value()),
            vfs_cache_pressure=int(vfs_spin.get_value()),
        )
        log.run_command(
            cmd,
            task_name="커널 메모리 파라미터 적용",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_reset_sysctl(*_args) -> None:
        log.run_command(
            memory_opt.build_reset_sysctl_cmd(),
            task_name="커널 메모리 파라미터 기본값 복원",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_enable_zram(*_args) -> None:
        cmd = memory_opt.build_enable_zram_cmd(percent=int(zram_spin.get_value()))
        log.run_command(
            cmd,
            task_name="ZRAM 압축 스왑 활성화",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_disable_zram(*_args) -> None:
        log.run_command(
            memory_opt.build_disable_zram_cmd(),
            task_name="ZRAM 압축 스왑 비활성화",
            on_complete=lambda _rc: refresh_status(),
            disable_widgets=busy_buttons,
        )

    def on_fill_desktop_preset(*_args) -> None:
        swappiness_spin.set_value(10)
        vfs_spin.set_value(50)
        log.log_line("[안내] 데스크톱 추천값(swappiness=10, vfs_cache_pressure=50)을 입력했습니다. '커널 설정 적용'을 누르세요.")

    drop_cache_btn.connect("clicked", on_drop_caches)
    flush_swap_btn.connect("clicked", on_flush_swap)
    refresh_btn.connect("clicked", refresh_status)
    preset_desktop_btn.connect("clicked", on_fill_desktop_preset)
    apply_sysctl_btn.connect("clicked", on_apply_sysctl)
    reset_sysctl_btn.connect("clicked", on_reset_sysctl)
    enable_zram_btn.connect("clicked", on_enable_zram)
    disable_zram_btn.connect("clicked", on_disable_zram)

    refresh_status()
    return page
