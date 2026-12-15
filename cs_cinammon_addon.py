#!/usr/bin/python3
"""Cinnamon System Settings module: Cinammon Addon (Korean Mint Utilities).

Install or symlink this file into:
    /usr/share/cinnamon/cinnamon-settings/modules/cs_cinammon_addon.py
Then run:
    cinnamon-settings cinammon_addon
"""

from __future__ import annotations

import os
import sys

# cinnamon-settings calls util.strip_syspath_locals(), so resolve our real path
# (following symlinks) to import the sibling `cinammon_addon` package reliably.
_MODULE_DIR = os.path.dirname(os.path.realpath(__file__))
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
from SettingsWidgets import SidePage

from cinammon_addon.ui.tab_antigravity import build_antigravity_tab
from cinammon_addon.ui.tab_browsers import build_browsers_tab
from cinammon_addon.ui.tab_crd import build_crd_tab
from cinammon_addon.ui.tab_desktop_icons import build_desktop_icons_tab
from cinammon_addon.ui.tab_fonts import build_fonts_tab
from cinammon_addon.ui.tab_gdrive import build_gdrive_tab
from cinammon_addon.ui.tab_hangul import build_hangul_tab
from cinammon_addon.ui.tab_macros import build_macros_tab
from cinammon_addon.ui.tab_memory import build_memory_tab
from cinammon_addon.ui.tab_overlay import build_overlay_tab
from cinammon_addon.ui.tab_shortcuts import build_shortcuts_tab
from cinammon_addon.ui.tab_taskmgr import build_taskmgr_tab
from cinammon_addon.ui.tab_uninstaller import build_uninstaller_tab


def _wrap_scrollable(widget: Gtk.Widget) -> Gtk.ScrolledWindow:
    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroller.set_shadow_type(Gtk.ShadowType.NONE)
    scroller.set_min_content_height(520)
    scroller.add(widget)
    return scroller


class Module:
    name = "cinammon_addon"
    category = "prefs"
    comment = "한영키, 브라우저, Antigravity, Google Drive, 작업관리자, 매크로, 폰트, 바탕화면, 프로그램 삭제"

    def __init__(self, content_box):
        # Ensure custom SVG icon resolves even in --dev symlink mode
        assets_dir = os.path.join(_MODULE_DIR, "assets")
        if os.path.isdir(assets_dir):
            icon_theme = Gtk.IconTheme.get_default()
            if icon_theme is not None:
                icon_theme.append_search_path(assets_dir)

        keywords = (
            "cinnamon, addon, hangul, korean, fcitx5, chrome, whale, antigravity, ide, "
            "gdrive, google drive, rclone, task manager, monitor, htop, btop, macro, hotkey, "
            "font, pretendard, d2coding, nanum, noto, desktop, icon, shortcut, launcher, "
            "uninstall, remove, delete, program, app, overlay, cpu, memory, ram, battery, widget, zram, swappiness, cache, "
            "remote, chrome remote desktop, crd, vnc, autologin, "
            "시나몬, 애드온, 한영, 입력기, 크롬, 웨일, 구글드라이브, 안티그래비티, 작업관리자, 매크로, 단축키, "
            "폰트, 글꼴, 바탕화면, 아이콘, 바로가기, 프로그램, 삭제, 제거, 오버레이, 배터리, 메모리, 최적화, 스왑, 원격, 데스크톱, 자동로그인, cpu"
        )
        side_page = SidePage(
            "시나몬 애드온",
            "cinammon-addon",
            keywords,
            content_box,
            module=self,
        )
        self.sidePage = side_page
        self.nav_stack: Gtk.Stack | None = None

    def _loadCheck(self):
        return True

    def on_module_selected(self):
        if not self.loaded:
            root_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            root_box.expand = True  # Checked by SidePage.build() to pack with expand/fill

            stack = Gtk.Stack()
            stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            stack.set_transition_duration(120)
            stack.set_hexpand(True)
            stack.set_vexpand(True)
            self.nav_stack = stack

            sidebar = Gtk.StackSidebar()
            sidebar.set_stack(stack)
            sidebar.set_size_request(165, -1)

            separator = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)

            sections = [
                ("hangul", "한영키 최적화", build_hangul_tab),
                ("shortcuts", "단축키 관리", build_shortcuts_tab),
                ("macros", "매크로 편집", build_macros_tab),
                ("browsers", "브라우저", build_browsers_tab),
                ("antigravity", "Antigravity IDE", build_antigravity_tab),
                ("gdrive", "Google Drive", build_gdrive_tab),
                ("crd", "원격 데스크톱", build_crd_tab),
                ("taskmgr", "작업관리자", build_taskmgr_tab),
                ("memory", "메모리 최적화", build_memory_tab),
                ("overlay", "시스템 오버레이", build_overlay_tab),
                ("fonts", "폰트 관리", build_fonts_tab),
                ("desktop", "바탕화면 아이콘", build_desktop_icons_tab),
                ("uninstaller", "프로그램 삭제", build_uninstaller_tab),
            ]
            for page_id, title, builder in sections:
                stack.add_titled(_wrap_scrollable(builder()), page_id, title)

            root_box.pack_start(sidebar, False, False, 0)
            root_box.pack_start(separator, False, False, 0)
            root_box.pack_start(stack, True, True, 0)

            self.sidePage.add_widget(root_box)
