#!/usr/bin/env python3
"""Google Chrome & Naver Whale installation, status check, and updates."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .runner import build_privileged_cmd, run_sync


@dataclass
class BrowserSpec:
    key: str
    display_name: str
    package_name: str
    description: str
    install_action: str
    update_action: str
    remove_action: str


@dataclass
class BrowserStatus:
    spec: BrowserSpec
    installed: bool
    installed_version: Optional[str]
    candidate_version: Optional[str]

    @property
    def update_available(self) -> bool:
        return bool(
            self.installed
            and self.installed_version
            and self.candidate_version
            and self.candidate_version != "(none)"
            and self.candidate_version != self.installed_version
        )


BROWSERS: dict[str, BrowserSpec] = {
    "chrome": BrowserSpec(
        key="chrome",
        display_name="Google Chrome",
        package_name="google-chrome-stable",
        description="Google 공식 안정화(.deb / APT 저장소) 버전",
        install_action="install-chrome",
        update_action="update-chrome",
        remove_action="remove-chrome",
    ),
    "whale": BrowserSpec(
        key="whale",
        display_name="Naver Whale",
        package_name="naver-whale-stable",
        description="NAVER 공식 안정화(.deb / APT 저장소) 버전",
        install_action="install-whale",
        update_action="update-whale",
        remove_action="remove-whale",
    ),
}


def parse_apt_policy(output: str) -> tuple[Optional[str], Optional[str]]:
    """Parse Installed and Candidate versions from `apt-cache policy` output."""
    installed: Optional[str] = None
    candidate: Optional[str] = None
    for line in output.splitlines():
        m_inst = re.match(r"^\s*(?:Installed|설치):\s*(.+)$", line)
        if m_inst:
            val = m_inst.group(1).strip()
            installed = None if val in ("(none)", "(없음)") else val
            continue
        m_cand = re.match(r"^\s*(?:Candidate|후보):\s*(.+)$", line)
        if m_cand:
            val = m_cand.group(1).strip()
            candidate = None if val in ("(none)", "(없음)") else val
    return installed, candidate


def get_browser_status(browser_key: str) -> BrowserStatus:
    spec = BROWSERS[browser_key]
    dpkg_res = run_sync(["dpkg-query", "-W", "-f=${Status}\t${Version}\n", spec.package_name])
    installed = False
    installed_ver: Optional[str] = None

    if dpkg_res.ok and "\t" in dpkg_res.stdout:
        status_str, ver_str = dpkg_res.stdout.strip().split("\t", 1)
        if "install ok installed" in status_str:
            installed = True
            installed_ver = ver_str.strip()

    policy_res = run_sync(["apt-cache", "policy", spec.package_name])
    _, candidate_ver = parse_apt_policy(policy_res.stdout) if policy_res.ok else (None, None)

    return BrowserStatus(
        spec=spec,
        installed=installed,
        installed_version=installed_ver,
        candidate_version=candidate_ver,
    )


def build_install_cmd(browser_key: str) -> list[str]:
    return build_privileged_cmd(BROWSERS[browser_key].install_action)


def build_update_cmd(browser_key: str) -> list[str]:
    return build_privileged_cmd(BROWSERS[browser_key].update_action)


def build_remove_cmd(browser_key: str) -> list[str]:
    return build_privileged_cmd(BROWSERS[browser_key].remove_action)
