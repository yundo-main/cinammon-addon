#!/usr/bin/env python3
"""Unit tests for cinammon_addon backend modules."""

from __future__ import annotations

import stat
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

from cinammon_addon.runner import CommandResult
from cinammon_addon import (
    browsers,
    crd,
    desktop_files,
    fonts,
    gdrive,
    hangul,
    macros,
    memory_opt,
    overlay,
    shortcuts,
    taskmgr,
    terminal_paste,
    uninstaller,
)



class TestHangulBackend(unittest.TestCase):
    def test_update_ini_sections_preserves_comments_and_updates_keys(self) -> None:
        original = (
            "# Header comment\n"
            "[Hotkey/TriggerKeys]\n"
            "0=Control+space\n"
            "1=Hangul\n\n"
            "[Behavior]\n"
            "# Keep this comment\n"
            "ActiveByDefault=True\n"
            "Unrelated=Yes\n"
        )
        updated = hangul.update_ini_sections(
            original,
            {
                "Hotkey/TriggerKeys": {"0": "Hangul", "1": None},
                "Behavior": {
                    "ActiveByDefault": "False",
                    "PreloadInputMethod": "True",
                },
                "NewSection": {"Foo": "Bar"},
            },
        )
        self.assertIn("# Header comment", updated)
        self.assertIn("# Keep this comment", updated)
        self.assertIn("Unrelated=Yes", updated)
        self.assertIn("0=Hangul", updated)
        self.assertNotIn("1=Hangul", updated)
        self.assertIn("ActiveByDefault=False", updated)
        self.assertIn("PreloadInputMethod=True", updated)
        self.assertIn("[NewSection]\nFoo=Bar", updated)

    def test_optimize_fcitx5_and_fcitx4_configs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            ok5, logs5 = hangul.optimize_fcitx5_config(
                home_dir=home,
                single_hangul_trigger=True,
                disable_switch_popup=True,
                share_state="Program",
            )
            self.assertTrue(ok5)
            self.assertTrue(len(logs5) >= 2)
            self.assertTrue(hangul._fcitx5_is_optimized(home / ".config" / "fcitx5"))
            self.assertIn("Name=hangul", (home / ".config" / "fcitx5" / "profile").read_text(encoding="utf-8"))
            self.assertIn("Keyboard=Dubeolsik", (home / ".config" / "fcitx5" / "conf" / "hangul.conf").read_text(encoding="utf-8"))

            ok4, _ = hangul.optimize_fcitx4_config(home_dir=home, disable_switch_popup=True)
            self.assertTrue(ok4)
            self.assertTrue(hangul._fcitx4_is_optimized(home / ".config" / "fcitx"))

    def test_menu_key_disable_and_restore_autostart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            self.assertFalse(hangul.is_menu_key_disabled(home))

            ok_on, _ = hangul.set_menu_key_disabled(True, home_dir=home, apply_now=False)
            self.assertTrue(ok_on)
            self.assertTrue(hangul.is_menu_key_disabled(home))
            autostart_text = hangul.get_menu_key_autostart_path(home).read_text(encoding="utf-8")
            self.assertIn("keycode 135 = NoSymbol", autostart_text)

            ok_off, _ = hangul.set_menu_key_disabled(False, home_dir=home, apply_now=False)
            self.assertTrue(ok_off)
            self.assertFalse(hangul.is_menu_key_disabled(home))
            self.assertFalse(hangul.get_menu_key_autostart_path(home).exists())

            self.assertFalse(hangul.is_key_repeat_guard_enabled(home))
            ok_rep_on, _ = hangul.set_key_repeat_guard(True, home_dir=home, apply_now=False)
            self.assertTrue(ok_rep_on)
            self.assertTrue(hangul.is_key_repeat_guard_enabled(home))
            self.assertIn("xset r on", hangul.get_key_repeat_autostart_path(home).read_text(encoding="utf-8"))
            ok_rep_off, _ = hangul.set_key_repeat_guard(False, home_dir=home, apply_now=False)
            self.assertTrue(ok_rep_off)
            self.assertFalse(hangul.is_key_repeat_guard_enabled(home))


class TestBrowsersBackend(unittest.TestCase):
    def test_parse_apt_policy_english_and_korean(self) -> None:
        en_out = (
            "google-chrome-stable:\n"
            "  Installed: 130.0.1-1\n"
            "  Candidate: 131.0.2-1\n"
        )
        self.assertEqual(browsers.parse_apt_policy(en_out), ("130.0.1-1", "131.0.2-1"))

        ko_out = (
            "naver-whale-stable:\n"
            "  설치: (없음)\n"
            "  후보: 5.41.429.7-1\n"
        )
        self.assertEqual(browsers.parse_apt_policy(ko_out), (None, "5.41.429.7-1"))


class TestGDriveBackend(unittest.TestCase):
    def test_render_and_parse_systemd_unit_roundtrip(self) -> None:
        mount = Path("/tmp/test-gdrive-mount")
        unit = gdrive.render_systemd_unit(
            remote_name="gdrive",
            mount_dir=mount,
            vfs_cache_mode="full",
            rclone_bin="/usr/bin/rclone",
            fusermount_bin="/usr/bin/fusermount3",
        )
        self.assertIn("ExecStart=/usr/bin/rclone mount gdrive: /tmp/test-gdrive-mount", unit)
        self.assertIn("--vfs-cache-mode full", unit)
        self.assertIn("ExecStop=/usr/bin/fusermount3 -uz /tmp/test-gdrive-mount", unit)

        remote, parsed_mount = gdrive.parse_service_unit(unit)
        self.assertEqual(remote, "gdrive")
        self.assertEqual(parsed_mount, mount)

    def test_invalid_remote_name_rejected(self) -> None:
        with self.assertRaises(ValueError):
            gdrive.render_systemd_unit(remote_name="bad name; rm -rf /", mount_dir=Path("/tmp/x"))

    def test_nemo_bookmark_registration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bookmarks = root / "bookmarks"
            mount = root / "GoogleDrive"
            ok, _ = gdrive.ensure_nemo_bookmark(mount, bookmarks_file=bookmarks)
            self.assertTrue(ok)
            self.assertTrue(gdrive.has_nemo_bookmark(mount, bookmarks_file=bookmarks))


class TestTaskMgrAndMacrosBackend(unittest.TestCase):
    def test_taskmgr_target_roundtrip(self) -> None:
        self.assertEqual(taskmgr.target_key_from_command("gnome-system-monitor"), "gnome_system_monitor")
        mc_cmd = taskmgr.target_command_for("mission_center")
        self.assertIn(taskmgr.MISSION_CENTER_FLATPAK_ID, mc_cmd)
        self.assertEqual(taskmgr.target_key_from_command(mc_cmd), "mission_center")
        self.assertEqual(taskmgr.target_key_from_command("gnome-terminal -- btop"), "btop")
        self.assertEqual(taskmgr.target_key_from_command("xterm -e htop"), "htop")

    def test_macro_save_load_and_key_sequence_parser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "macros.json"
            sample = [
                macros.MacroEntry(
                    macro_id="abc12345",
                    name="한글 인사",
                    shortcut="<Primary><Alt>h",
                    action_type="text",
                    payload="안녕하세요!\n반갑습니다.",
                    delay_ms=120,
                    enabled=True,
                ),
                macros.MacroEntry(
                    macro_id="def67890",
                    name="복사 후 전환",
                    shortcut="<Super>1",
                    action_type="keys",
                    payload="ctrl+a, delay:100, ctrl+c\n# comment\nalt+Tab, ctrl+v",
                    delay_ms=50,
                    enabled=False,
                ),
            ]
            macros.save_macros(sample, config_file=cfg)
            loaded = macros.load_macros(config_file=cfg)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(loaded[0].name, "한글 인사")
            self.assertEqual(loaded[0].binding_id, "cinammon-addon-macro-abc12345")
            self.assertEqual(loaded[1].enabled, False)

            steps = macros.parse_key_sequence(loaded[1].payload)
            self.assertEqual(
                steps,
                [
                    ("key", "ctrl+a"),
                    ("delay", "100"),
                    ("key", "ctrl+c"),
                    ("key", "alt+Tab"),
                    ("key", "ctrl+v"),
                ],
            )

            found = macros.find_macro_by_id("abc12345", config_file=cfg)
            self.assertIsNotNone(found)
            assert found is not None
            self.assertEqual(found.payload, "안녕하세요!\n반갑습니다.")

            preset = macros.create_backspace_toggle_preset()
            self.assertEqual(preset.action_type, "repeat")
            self.assertEqual(preset.payload, "BackSpace")
            self.assertEqual(preset.shortcut, "<Super>BackSpace")
            macros.save_macros([preset], config_file=cfg)
            reloaded = macros.load_macros(config_file=cfg)
            self.assertEqual(len(reloaded), 1)
            self.assertEqual(reloaded[0].action_type, "repeat")
            self.assertEqual(reloaded[0].delay_ms, 60)

            pid_dir = Path(tmp) / "pids"
            self.assertIsNone(macros.get_running_repeat_pid(preset.macro_id, pid_dir=pid_dir))
            self.assertEqual(macros.stop_all_repeat_macros(pid_dir=pid_dir), 0)


class TestFontsBackend(unittest.TestCase):
    def test_extract_fonts_from_zip_and_local_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            font_zip = root / "Pretendard-1.3.9.zip"
            user_fonts = root / "user_fonts"

            with zipfile.ZipFile(font_zip, "w") as zf:
                zf.writestr("public/static/Pretendard-Regular.otf", b"OTTOdummy")
                zf.writestr("public/static/Pretendard-Bold.otf", b"OTTOdummy2")
                zf.writestr("public/variable/PretendardVariable.ttf", b"TTFdummy")
                zf.writestr("__MACOSX/._Pretendard-Regular.otf", b"junk")

            extracted = fonts.extract_fonts_from_zip(
                font_zip,
                user_fonts / "Pretendard",
                prefer_dir_hint="public/static",
            )
            self.assertEqual(len(extracted), 2)
            self.assertTrue((user_fonts / "Pretendard" / "Pretendard-Regular.otf").exists())

            st = fonts.get_font_status("pretendard", user_fonts_dir=user_fonts)
            self.assertTrue(st.installed)

            single_ttf = root / "MyCustom.ttf"
            single_ttf.write_bytes(b"TTFcustom")
            ok_local, msg_local = fonts.install_local_font(single_ttf, user_fonts_dir=user_fonts)
            self.assertTrue(ok_local, msg_local)
            self.assertTrue((user_fonts / "Custom" / "MyCustom.ttf").exists())

    def test_select_github_zip_asset(self) -> None:
        release = {
            "assets": [
                {"name": "PretendardJP-1.3.9.zip", "browser_download_url": "https://example.com/jp.zip"},
                {"name": "Pretendard-1.3.9.zip", "browser_download_url": "https://example.com/full.zip"},
            ]
        }
        self.assertEqual(
            fonts._select_github_zip_asset(release, "pretendard"),
            "https://example.com/full.zip",
        )


class TestDesktopFiles(unittest.TestCase):
    def test_parse_prefers_korean_name_and_skips_hidden_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "app.desktop"
            body = "[Desktop Entry]\nName=App\nName[ko]=앱\nExec=app %U\nIcon=app\n[Desktop Action x]\nName=Other\n"
            path.write_text(body, encoding="utf-8")
            info = desktop_files.parse_desktop_file(path)
            assert info is not None
            self.assertEqual((info.name, info.exec_cmd, info.icon), ("앱", "app %U", "app"))
            path.write_text(body.replace("Icon=app\n", "Icon=app\nNoDisplay=true\n"), encoding="utf-8")
            self.assertIsNone(desktop_files.parse_desktop_file(path))


class TestUninstallerBackend(unittest.TestCase):
    def test_apt_programs_are_read_from_desktop_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "app.desktop"
            path.write_text("[Desktop Entry]\nName=App\nExec=app\n", encoding="utf-8")
            result = CommandResult(1, "", "")
            with mock.patch.object(uninstaller, "run_sync", return_value=result) as run:
                self.assertEqual(uninstaller.list_apt_gui_programs(Path(tmp)), [])
            self.assertTrue(run.called)

    def test_protected_and_invalid_apt_packages_blocked(self) -> None:
        self.assertTrue(uninstaller.is_protected_apt_package("cinnamon"))
        self.assertTrue(uninstaller.is_protected_apt_package("linux-image-generic"))
        self.assertTrue(uninstaller.is_protected_apt_package("sudo"))
        self.assertFalse(uninstaller.is_protected_apt_package("google-chrome-stable"))

        with self.assertRaises(ValueError):
            uninstaller.build_remove_apt_cmd("cinnamon-desktop-data")
        with self.assertRaises(ValueError):
            uninstaller.build_remove_apt_cmd("bad;rm -rf /")

        cmd = uninstaller.build_remove_apt_cmd("google-chrome-stable", purge=True)
        self.assertIn("purge-apt-package", cmd)
        self.assertIn("google-chrome-stable", cmd)

    def test_parse_flatpak_and_remove_local_app(self) -> None:
        fp_out = "com.hunterwittenborn.Celeste\tCeleste\t0.8.3\n"
        parsed = uninstaller.parse_flatpak_list(fp_out)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].identifier, "com.hunterwittenborn.Celeste")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            apps_dir = root / "applications"
            opt_dir = root / "opt"
            app_dir = opt_dir / "demo-app"
            app_dir.mkdir(parents=True)
            apps_dir.mkdir(parents=True)
            exe = app_dir / "demo"
            exe.write_text("#!/bin/sh\n", encoding="utf-8")
            desktop = apps_dir / "demo.desktop"
            desktop.write_text(
                f"[Desktop Entry]\nType=Application\nName=Demo App\nExec={exe}\n",
                encoding="utf-8",
            )
            local_list = uninstaller.list_local_programs(local_apps_dir=apps_dir)
            self.assertEqual(len(local_list), 1)

            ok, _ = uninstaller.remove_local_program(local_list[0], local_opt_root=opt_dir)
            self.assertTrue(ok)
            self.assertFalse(desktop.exists())
            self.assertFalse(app_dir.exists())


class TestShortcutsBackend(unittest.TestCase):
    def test_toggle_accel_in_list_preserves_existing_and_is_case_insensitive(self) -> None:
        base = ["<Control><Shift>Print"]
        added = shortcuts.toggle_accel_in_list(base, "<Super><Shift>s", True)
        self.assertEqual(added, ["<Control><Shift>Print", "<Super><Shift>s"])

        dedup = shortcuts.toggle_accel_in_list(added, "<super><shift>S", True)
        self.assertEqual(len(dedup), 2)

        removed = shortcuts.toggle_accel_in_list(added, "<Super><Shift>s", False)
        self.assertEqual(removed, ["<Control><Shift>Print"])

    def test_delete_user_custom_shortcut_guards_prefix(self) -> None:
        ok, msg = shortcuts.delete_user_custom_shortcut("custom0")
        self.assertFalse(ok)
        self.assertIn("사용자 단축키", msg)

    def test_resolve_sound_applet_conflict(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as tmp:
            spice_dir = Path(tmp)
            cfg = spice_dir / "sound@cinnamon.org.json"
            cfg.write_text(
                json.dumps({"keyOpen": {"type": "keybinding", "default": "<Shift><Super>s", "value": "<Shift><Super>s"}}),
                encoding="utf-8",
            )
            note = shortcuts.resolve_sound_applet_conflict(release=True, spice_dir=spice_dir)
            self.assertIsNotNone(note)
            self.assertEqual(json.loads(cfg.read_text(encoding="utf-8"))["keyOpen"]["value"], "")

            shortcuts.resolve_sound_applet_conflict(release=False, spice_dir=spice_dir)
            self.assertEqual(json.loads(cfg.read_text(encoding="utf-8"))["keyOpen"]["value"], "<Shift><Super>s")


class TestOverlayBackend(unittest.TestCase):
    def test_proc_stat_and_meminfo_parsers(self) -> None:
        stat1 = "cpu  100 0 100 800 0 0 0 0 0 0\n"
        stat2 = "cpu  150 0 150 900 0 0 0 0 0 0\n"
        p1 = overlay.parse_proc_stat_cpu(stat1)
        p2 = overlay.parse_proc_stat_cpu(stat2)
        self.assertEqual(overlay.compute_cpu_percent(p1, p2), 50.0)

        meminfo = "MemTotal:       8388608 kB\nMemAvailable:   4194304 kB\n"
        pct, used_gb, total_gb = overlay.parse_proc_meminfo(meminfo)
        self.assertEqual(pct, 50.0)
        self.assertEqual(used_gb, 4.0)
        self.assertEqual(total_gb, 8.0)

    def test_overlay_config_and_autostart_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_file = root / "overlay.json"
            auto_dir = root / "autostart"

            cfg = overlay.OverlayConfig(
                position="bottom-right",
                layer="above",
                opacity_pct=85,
                interval_sec=1.5,
                show_disk=True,
                show_battery=False,
                locked=True,
            )
            overlay.save_config(cfg, config_file=cfg_file)
            loaded = overlay.load_config(config_file=cfg_file)
            self.assertEqual(loaded.position, "bottom-right")
            self.assertEqual(loaded.layer, "above")
            self.assertEqual(loaded.opacity_pct, 85)
            self.assertEqual(loaded.interval_sec, 1.5)
            self.assertTrue(loaded.show_disk)
            self.assertFalse(loaded.show_battery)
            self.assertTrue(loaded.locked)

            ok_on, _ = overlay.set_autostart(True, autostart_dir=auto_dir)
            self.assertTrue(ok_on)
            self.assertTrue((auto_dir / overlay.AUTOSTART_FILE_NAME).exists())

            ok_off, _ = overlay.set_autostart(False, autostart_dir=auto_dir)
            self.assertTrue(ok_off)
            self.assertFalse((auto_dir / overlay.AUTOSTART_FILE_NAME).exists())

    def test_read_battery_info_variants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ps = Path(tmp)
            # Desktop with no battery
            self.assertIsNone(overlay.read_battery_info(ps))

            # Peripheral device battery must be ignored
            mouse = ps / "hidpp_battery_0"
            mouse.mkdir()
            (mouse / "type").write_text("Battery\n", encoding="utf-8")
            (mouse / "scope").write_text("Device\n", encoding="utf-8")
            (mouse / "capacity").write_text("50\n", encoding="utf-8")
            self.assertIsNone(overlay.read_battery_info(ps))

            # System battery CMB0 + AC online (Not charging)
            ac = ps / "AC"
            ac.mkdir()
            (ac / "type").write_text("Mains\n", encoding="utf-8")
            (ac / "online").write_text("1\n", encoding="utf-8")

            cmb = ps / "CMB0"
            cmb.mkdir()
            (cmb / "type").write_text("Battery\n", encoding="utf-8")
            (cmb / "present").write_text("1\n", encoding="utf-8")
            (cmb / "status").write_text("Not charging\n", encoding="utf-8")
            (cmb / "capacity").write_text("96\n", encoding="utf-8")
            (cmb / "energy_now").write_text("32610000\n", encoding="utf-8")
            (cmb / "energy_full").write_text("34010000\n", encoding="utf-8")
            (cmb / "power_now").write_text("17000\n", encoding="utf-8")

            info = overlay.read_battery_info(ps)
            assert info is not None
            self.assertAlmostEqual(info.percent, 95.9, delta=0.2)
            self.assertEqual(info.status, "Not charging")
            self.assertTrue(info.ac_online)
            self.assertIsNone(info.remaining_min)

            # Discharging battery with realistic power draw -> remaining minutes
            (ac / "online").write_text("0\n", encoding="utf-8")
            (cmb / "status").write_text("Discharging\n", encoding="utf-8")
            (cmb / "energy_now").write_text("20000000\n", encoding="utf-8")
            (cmb / "power_now").write_text("10000000\n", encoding="utf-8")
            info2 = overlay.read_battery_info(ps)
            assert info2 is not None
            self.assertEqual(info2.status, "Discharging")
            self.assertFalse(info2.ac_online)
            self.assertEqual(info2.remaining_min, 120)

        upower_discharging = "  state: discharging\n  time to empty: 3.5 hours\n"
        self.assertEqual(overlay.parse_upower_remaining_minutes(upower_discharging, "Discharging"), 210)
        self.assertIsNone(overlay.parse_upower_remaining_minutes(upower_discharging, "Charging"))

        upower_charging = "  state: charging\n  time to full: 22.2 minutes\n"
        self.assertEqual(overlay.parse_upower_remaining_minutes(upower_charging, "Charging"), 22)


class TestMemoryOptBackend(unittest.TestCase):
    def test_detailed_meminfo_and_top_processes_parsing(self) -> None:
        raw_mem = (
            "MemTotal:       8388608 kB\n"
            "MemFree:        1048576 kB\n"
            "MemAvailable:   4194304 kB\n"
            "Buffers:         262144 kB\n"
            "Cached:         1835008 kB\n"
            "SReclaimable:    262144 kB\n"
            "SwapTotal:      2097152 kB\n"
            "SwapFree:       1572864 kB\n"
        )
        m = memory_opt.parse_detailed_meminfo(raw_mem)
        self.assertEqual(m["mem_total_gb"], 8.0)
        self.assertEqual(m["mem_used_gb"], 4.0)
        self.assertEqual(m["mem_avail_gb"], 4.0)
        self.assertEqual(m["swap_total_gb"], 2.0)
        self.assertEqual(m["swap_used_gb"], 0.5)
        self.assertEqual(m["swap_used_pct"], 25.0)

        ps_out = "  1234 chrome 524288 6.5\n  5678 antigravity-ide 262144 3.2\n"
        procs = memory_opt.parse_top_memory_processes(ps_out, limit=5)
        self.assertEqual(len(procs), 2)
        self.assertEqual(procs[0].name, "chrome")
        self.assertEqual(procs[0].rss_mb, 512.0)

    def test_sysctl_and_zram_validation_and_flush_safety(self) -> None:
        with self.assertRaises(ValueError):
            memory_opt.build_apply_sysctl_cmd(150, 50)
        with self.assertRaises(ValueError):
            memory_opt.build_enable_zram_cmd(5)

        safe_st = memory_opt.MemoryStatus(
            mem_total_gb=8.0, mem_used_gb=4.0, mem_avail_gb=4.0, mem_cached_gb=1.5,
            mem_used_pct=50.0, swap_total_gb=2.0, swap_used_gb=0.5, swap_used_pct=25.0,
            swappiness=60, vfs_cache_pressure=100, zram_installed=False, zram_active=False,
            zram_summary="비활성", custom_sysctl_exists=False,
        )
        self.assertTrue(memory_opt.can_safely_flush_swap(safe_st)[0])

        unsafe_st = memory_opt.MemoryStatus(
            mem_total_gb=8.0, mem_used_gb=7.6, mem_avail_gb=0.4, mem_cached_gb=0.2,
            mem_used_pct=95.0, swap_total_gb=2.0, swap_used_gb=1.2, swap_used_pct=60.0,
            swappiness=60, vfs_cache_pressure=100, zram_installed=False, zram_active=False,
            zram_summary="비활성", custom_sysctl_exists=False,
        )
        self.assertFalse(memory_opt.can_safely_flush_swap(unsafe_st)[0])


class TestCrdBackend(unittest.TestCase):
    def test_session_script_display0_detection_and_manual(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            session_file = root / ".chrome-remote-desktop-session"
            ok, _ = crd.ensure_session_script(session_file=session_file)
            self.assertTrue(ok)
            content = session_file.read_text(encoding="utf-8")
            self.assertIn("dbus-run-session", content)
            self.assertIn("cinnamon-session-cinnamon2d", content)

            fake_lib = root / "shared_lib.py"
            fake_lib.write_text("# original\n", encoding="utf-8")
            self.assertFalse(crd.is_display0_patched(fake_lib))
            fake_lib.write_text(f"# {crd.DISPLAY0_PATCH_MARKER}\n", encoding="utf-8")
            self.assertTrue(crd.is_display0_patched(fake_lib))

            fake_xw = root / "Xwrapper.config"
            fake_xw.write_text("allowed_users=console\n", encoding="utf-8")
            self.assertFalse(crd.is_xwrapper_anybody(fake_xw))
            fake_xw.write_text("allowed_users=anybody\n", encoding="utf-8")
            self.assertTrue(crd.is_xwrapper_anybody(fake_xw))

        self.assertIn("DISPLAY=:0", crd.read_manual_text())
        with self.assertRaises(ValueError):
            crd.build_service_cmd("invalid-action")

    def test_lightdm_autologin_detection_and_lock_on_login(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            conf_dir = root / "lightdm.conf.d"
            conf_dir.mkdir()
            main_conf = root / "lightdm.conf"
            self.assertFalse(crd.is_lightdm_autologin_enabled("alice", conf_dir=conf_dir, main_conf=main_conf))

            (conf_dir / "80-cinammon-addon-autologin.conf").write_text(
                "[Seat:*]\nautologin-user=alice\nautologin-user-timeout=0\n",
                encoding="utf-8",
            )
            self.assertTrue(crd.is_lightdm_autologin_enabled("alice", conf_dir=conf_dir, main_conf=main_conf))
            self.assertFalse(crd.is_lightdm_autologin_enabled("bob", conf_dir=conf_dir, main_conf=main_conf))

            home = root / "home"
            self.assertFalse(crd.is_lock_on_login_enabled(home))
            ok_on, _ = crd.set_lock_on_login(True, home_dir=home)
            self.assertTrue(ok_on)
            self.assertTrue(crd.is_lock_on_login_enabled(home))
            self.assertIn("cinnamon-screensaver-command -l", crd.get_lock_on_login_path(home).read_text(encoding="utf-8"))

            ok_off, _ = crd.set_lock_on_login(False, home_dir=home)
            self.assertTrue(ok_off)
            self.assertFalse(crd.is_lock_on_login_enabled(home))

        cmd_en = crd.build_lightdm_autologin_cmd(True, username="alice")
        self.assertIn("set-lightdm-autologin", cmd_en)
        self.assertIn("enable", cmd_en)
        self.assertIn("alice", cmd_en)


class TestCrdSetupSteps(unittest.TestCase):
    def _status(self, **kw) -> crd.CrdStatus:
        base = dict(
            username="alice", installed=False, version=None, held=False, service_active=False,
            service_enabled=False, host_registered=False, display0_patched=False, xwrapper_anybody=True,
            session_script_ready=True, active_host_display=None,
        )
        base.update(kw)
        return crd.CrdStatus(**base)

    def test_steps_finish_in_order(self) -> None:
        self.assertEqual(crd.get_setup_steps(self._status()), [False] * 4)
        # Registered before the screen sharing step: step 2 is still the next one
        st = self._status(installed=True, host_registered=True, service_active=True, service_enabled=True)
        self.assertEqual(crd.get_setup_steps(st), [True, False, False, False])
        st.display0_patched = True
        self.assertEqual(crd.get_setup_steps(st), [True] * 4)
        st.service_enabled = False
        self.assertEqual(crd.get_setup_steps(st), [True, True, True, False])

    def test_host_owner_reads_only_the_account(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            conf = Path(tmp)
            self.assertFalse(crd.is_host_registered(conf))
            self.assertIsNone(crd.get_host_owner(conf))
            (conf / "host#1.json").write_text("not json", encoding="utf-8")
            self.assertIsNone(crd.get_host_owner(conf))
            (conf / "host#2.json").write_text(
                '{"host_owner": "alice@example.com", "private_key": "x"}', encoding="utf-8"
            )
            self.assertTrue(crd.is_host_registered(conf))
            self.assertEqual(crd.get_host_owner(conf), "alice@example.com")

    def test_registration_terminal_keeps_no_history(self) -> None:
        with mock.patch.object(crd, "find_terminal_command", side_effect=lambda c: ["term", c]), \
                mock.patch.object(crd, "launch_detached", return_value=True) as launch:
            self.assertTrue(crd.open_registration_terminal())
        self.assertIn("HISTFILE= exec bash -i", launch.call_args[0][0][1])


class TestHangulSetupSteps(unittest.TestCase):
    def test_steps_finish_in_order(self) -> None:
        st = hangul.HangulStatus(
            active_im_config="ibus", running_im="fcitx5",
            fcitx5_installed=True, fcitx5_hangul_installed=True, ibus_hangul_installed=False,
            cinnamon_menu_hangul_enabled=False, ralt_hangul_enabled=True, rctrl_hanja_enabled=False,
            menu_key_disabled=False, key_repeat_x11_on=True, key_repeat_guard_enabled=False,
            xkb_options=[], fcitx5_optimized=False, fcitx4_optimized=False,
        )
        self.assertEqual(hangul.get_setup_steps(st, True), [False] * 4)
        st.active_im_config = "fcitx5"
        self.assertEqual(hangul.get_setup_steps(st, True), [True, True, False, False])
        st.fcitx5_optimized = True
        self.assertEqual(hangul.get_setup_steps(st, False), [True, True, True, False])
        self.assertEqual(hangul.get_setup_steps(st, True), [True] * 4)
        self.assertTrue(hangul.is_fcitx_session({"XMODIFIERS": "@im=fcitx"}))
        self.assertFalse(hangul.is_fcitx_session({"XMODIFIERS": "@im=ibus"}))


class TestTerminalPaste(unittest.TestCase):
    def test_enable_disable_keeps_user_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = Path(tmp) / ".inputrc"
            self.assertTrue(terminal_paste.set_enabled(True, rc)[0])
            self.assertIn("$include /etc/inputrc", rc.read_text(encoding="utf-8"))
            self.assertTrue(terminal_paste.is_enabled(rc))
            # A block from an older version shows as off, and switching on updates it.
            rc.write_text(rc.read_text(encoding="utf-8").replace('"\\C-v": ""\n', ""), encoding="utf-8")
            self.assertFalse(terminal_paste.is_enabled(rc))
            terminal_paste.set_enabled(True, rc)
            self.assertTrue(terminal_paste.is_enabled(rc))
            self.assertTrue(terminal_paste.set_enabled(False, rc)[0])
            self.assertFalse(rc.exists())

            rc.write_text("set bell-style none", encoding="utf-8")
            terminal_paste.set_enabled(True, rc)
            terminal_paste.set_enabled(True, rc)
            text = rc.read_text(encoding="utf-8")
            self.assertEqual(text.count(terminal_paste.BLOCK_BEGIN), 1)
            self.assertNotIn("$include", text)
            terminal_paste.set_enabled(False, rc)
            self.assertEqual(rc.read_text(encoding="utf-8"), "set bell-style none\n")

            rc.write_text(terminal_paste.BLOCK_BEGIN + "\nset bell-style none\n", encoding="utf-8")
            self.assertFalse(terminal_paste.set_enabled(False, rc)[0])


if __name__ == "__main__":
    unittest.main()
