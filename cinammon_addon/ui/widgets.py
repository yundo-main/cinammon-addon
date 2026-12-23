#!/usr/bin/env python3
"""Shared GTK3 / XApp settings UI helpers."""

from __future__ import annotations

from typing import Callable, Sequence

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango
from xapp.GSettingsWidgets import SettingsLabel, SettingsWidget

from ..runner import run_async_stream


# Progress markers shared by the guided setup pages
STEP_DONE = "<span foreground='#2ec27e'><b>완료</b></span>"
STEP_NEXT = "<span foreground='#e5a50a'><b>지금 할 차례</b></span>"
STEP_WAIT = "<span foreground='#888888'>대기</span>"

_MODIFIER_KEYVALS = {
    Gdk.KEY_Shift_L,
    Gdk.KEY_Shift_R,
    Gdk.KEY_Control_L,
    Gdk.KEY_Control_R,
    Gdk.KEY_Alt_L,
    Gdk.KEY_Alt_R,
    Gdk.KEY_Super_L,
    Gdk.KEY_Super_R,
    Gdk.KEY_Meta_L,
    Gdk.KEY_Meta_R,
    Gdk.KEY_Hyper_L,
    Gdk.KEY_Hyper_R,
    Gdk.KEY_ISO_Level3_Shift,
    Gdk.KEY_Caps_Lock,
    Gdk.KEY_Num_Lock,
}


def format_accel_label(accel: str) -> str:
    """Convert a GTK/Cinnamon accelerator string into a readable label."""
    if not accel:
        return "미지정 (클릭하여 입력)"
    keyval, mods = Gtk.accelerator_parse(accel)
    if keyval == 0:
        return accel
    return Gtk.accelerator_get_label(keyval, mods) or accel


class ShortcutCaptureButton(Gtk.Box):
    """Interactive button that captures a keyboard shortcut in Cinnamon GSettings format."""

    def __init__(
        self,
        initial_accel: str = "",
        on_changed: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self._accel = initial_accel
        self._capturing = False
        self._on_changed = on_changed

        self.button = Gtk.ToggleButton()
        self.button.set_tooltip_text("클릭 후 원하는 키 조합을 누르세요 (ESC: 취소, BackSpace: 해제)")
        self.button.connect("toggled", self._on_toggled)
        self.button.connect("key-press-event", self._on_key_press)
        self.button.connect("focus-out-event", self._on_focus_out)

        self.clear_btn = Gtk.Button(label="해제")
        self.clear_btn.set_tooltip_text("단축키 비우기")
        self.clear_btn.connect("clicked", lambda *_: self.set_accel("", notify=True))

        self.pack_start(self.button, True, True, 0)
        self.pack_start(self.clear_btn, False, False, 0)
        self._refresh_label()

    def get_accel(self) -> str:
        return self._accel

    def set_accel(self, accel: str, notify: bool = False) -> None:
        self._accel = accel.strip()
        self._capturing = False
        if self.button.get_active():
            self.button.set_active(False)
        self._refresh_label()
        if notify and self._on_changed:
            self._on_changed(self._accel)

    def _refresh_label(self) -> None:
        if self._capturing:
            self.button.set_label("키 조합을 누르세요... (ESC 취소)")
        else:
            self.button.set_label(format_accel_label(self._accel))

    def _on_toggled(self, btn: Gtk.ToggleButton) -> None:
        self._capturing = btn.get_active()
        if self._capturing:
            btn.grab_focus()
        self._refresh_label()

    def _on_focus_out(self, *_args) -> bool:
        if self._capturing:
            self._capturing = False
            self.button.set_active(False)
            self._refresh_label()
        return False

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if not self._capturing:
            return False

        keyval = event.keyval
        if keyval in _MODIFIER_KEYVALS:
            return True

        mods = event.state & Gtk.accelerator_get_default_mod_mask()
        if mods == 0 and keyval == Gdk.KEY_Escape:
            self._capturing = False
            self.button.set_active(False)
            self._refresh_label()
            return True

        if mods == 0 and keyval == Gdk.KEY_BackSpace:
            self.set_accel("", notify=True)
            return True

        accel = Gtk.accelerator_name(keyval, mods)
        if accel:
            self.set_accel(accel, notify=True)
        return True


def set_suggested(button: Gtk.Button, suggested: bool) -> None:
    """Highlight a button as the one to press next."""
    ctx = button.get_style_context()
    if suggested:
        ctx.add_class("suggested-action")
    else:
        ctx.remove_class("suggested-action")


class HelpBanner(Gtk.Box):
    """Compact one-line summary bar with an expandable step-by-step Korean help guide."""

    def __init__(self, summary: str, details: str) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.set_margin_bottom(4)

        frame = Gtk.Frame()
        frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        inner.set_border_width(8)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        icon = Gtk.Image.new_from_icon_name("dialog-information-symbolic", Gtk.IconSize.MENU)
        summary_lbl = Gtk.Label()
        summary_lbl.set_markup(f"<b>안내</b>  {GLib.markup_escape_text(summary)}")
        summary_lbl.set_xalign(0.0)
        summary_lbl.set_line_wrap(True)

        toggle_btn = Gtk.ToggleButton(label="도움말")
        toggle_btn.set_tooltip_text("이 메뉴의 상세 사용법과 주의사항을 펼치거나 접습니다.")
        toggle_btn.set_valign(Gtk.Align.CENTER)

        header.pack_start(icon, False, False, 0)
        header.pack_start(summary_lbl, True, True, 0)
        header.pack_end(toggle_btn, False, False, 0)

        revealer = Gtk.Revealer()
        revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        revealer.set_transition_duration(150)

        detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        detail_box.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 2)
        detail_lbl = Gtk.Label(label=details)
        detail_lbl.set_xalign(0.0)
        detail_lbl.set_line_wrap(True)
        detail_lbl.set_selectable(True)
        detail_lbl.get_style_context().add_class("dim-label")
        detail_box.pack_start(detail_lbl, False, False, 0)
        revealer.add(detail_box)

        def _on_toggled(btn: Gtk.ToggleButton) -> None:
            opened = btn.get_active()
            revealer.set_reveal_child(opened)
            btn.set_label("닫기" if opened else "도움말")

        toggle_btn.connect("toggled", _on_toggled)

        inner.pack_start(header, False, False, 0)
        inner.pack_start(revealer, False, False, 0)
        frame.add(inner)
        self.pack_start(frame, False, True, 0)


class StatusRow(SettingsWidget):
    """A key-value status display row inside a SettingsSection."""

    def __init__(self, title: str, initial_value: str = "-", tooltip: str = "") -> None:
        super().__init__()
        self.label = SettingsLabel(title)
        self.value_label = Gtk.Label()
        self.value_label.set_xalign(1.0)
        self.value_label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        self.value_label.set_selectable(True)
        self.set_value(initial_value)

        self.pack_start(self.label, False, False, 0)
        self.pack_end(self.value_label, True, True, 0)
        if tooltip:
            self.set_tooltip_text(tooltip)

    def set_value(self, text: str, markup: bool = False) -> None:
        if markup:
            self.value_label.set_markup(text)
        else:
            self.value_label.set_text(text)


class ActionRow(SettingsWidget):
    """A settings row with title, optional subtitle, and right-aligned action widgets."""

    def __init__(self, title: str, subtitle: str = "", tooltip: str = "") -> None:
        super().__init__()
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.title_label = SettingsLabel(title)
        left_box.pack_start(self.title_label, False, False, 0)

        self.subtitle_label = None
        if subtitle:
            sub = Gtk.Label(label=subtitle)
            sub.set_xalign(0.0)
            sub.set_line_wrap(True)
            sub.get_style_context().add_class("dim-label")
            left_box.pack_start(sub, False, False, 0)
            self.subtitle_label = sub

        self.actions_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.actions_box.set_valign(Gtk.Align.CENTER)

        self.pack_start(left_box, True, True, 0)
        self.pack_end(self.actions_box, False, False, 0)
        if tooltip:
            self.set_tooltip_text(tooltip)

    def add_action(self, widget: Gtk.Widget) -> None:
        self.actions_box.pack_start(widget, False, False, 0)

    def set_subtitle(self, text: str) -> None:
        if self.subtitle_label is not None:
            self.subtitle_label.set_text(text)


class LogConsole(Gtk.Box):
    """Compact scrollable monospace log viewer with a busy spinner and clear button."""

    def __init__(self, title: str = "작업 로그", height: int = 150) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title_lbl = Gtk.Label()
        title_lbl.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>")
        title_lbl.set_xalign(0.0)
        header.pack_start(title_lbl, False, False, 0)

        self.spinner = Gtk.Spinner()
        header.pack_start(self.spinner, False, False, 4)

        self.status_label = Gtk.Label(label="대기 중")
        self.status_label.set_xalign(0.0)
        self.status_label.get_style_context().add_class("dim-label")
        header.pack_start(self.status_label, True, True, 0)

        clear_btn = Gtk.Button(label="지우기")
        clear_btn.connect("clicked", lambda *_: self.clear())
        header.pack_end(clear_btn, False, False, 0)

        self.pack_start(header, False, False, 0)

        self.buffer = Gtk.TextBuffer()
        self.text_view = Gtk.TextView(buffer=self.buffer)
        self.text_view.set_editable(False)
        self.text_view.set_cursor_visible(False)
        self.text_view.set_monospace(True)
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.text_view.set_left_margin(6)
        self.text_view.set_right_margin(6)
        self.text_view.set_top_margin(4)
        self.text_view.set_bottom_margin(4)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.set_min_content_height(height)
        scroller.set_shadow_type(Gtk.ShadowType.IN)
        scroller.add(self.text_view)
        self.pack_start(scroller, True, True, 0)

        self._busy = False

    @property
    def busy(self) -> bool:
        return self._busy

    def clear(self) -> None:
        self.buffer.set_text("")
        if not self._busy:
            self.status_label.set_text("대기 중")

    def append(self, text: str) -> None:
        end_iter = self.buffer.get_end_iter()
        self.buffer.insert(end_iter, text)
        mark = self.buffer.create_mark(None, self.buffer.get_end_iter(), False)
        self.text_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)
        self.buffer.delete_mark(mark)

    def log_line(self, text: str) -> None:
        if not text.endswith("\n"):
            text += "\n"
        self.append(text)

    def set_busy(self, busy: bool, status_text: str) -> None:
        self._busy = busy
        self.status_label.set_text(status_text)
        if busy:
            self.spinner.start()
        else:
            self.spinner.stop()

    def run_command(
        self,
        cmd: Sequence[str],
        task_name: str,
        on_complete: Callable[[int], None] | None = None,
        disable_widgets: Sequence[Gtk.Widget] = (),
    ) -> None:
        if self._busy:
            self.log_line("[안내] 이미 다른 작업이 실행 중입니다.")
            return

        for w in disable_widgets:
            w.set_sensitive(False)
        self.set_busy(True, f"{task_name} 진행 중...")
        self.log_line(f"\n=== {task_name} 시작 ===")

        def _on_line(line: str) -> None:
            GLib.idle_add(self.append, line)

        def _on_done(rc: int) -> None:
            def _finish() -> bool:
                for w in disable_widgets:
                    w.set_sensitive(True)
                if rc == 0:
                    self.set_busy(False, f"{task_name} 완료")
                    self.log_line(f"=== {task_name} 완료 (종료 코드: 0) ===")
                elif rc in (126, 127):
                    self.set_busy(False, f"{task_name} 취소 또는 실행 실패")
                    self.log_line(f"=== {task_name} 취소/실패 (종료 코드: {rc}) ===")
                else:
                    self.set_busy(False, f"{task_name} 실패 (코드 {rc})")
                    self.log_line(f"=== {task_name} 실패 (종료 코드: {rc}) ===")
                if on_complete:
                    on_complete(rc)
                return False

            GLib.idle_add(_finish)

        run_async_stream(cmd, _on_line, _on_done)
