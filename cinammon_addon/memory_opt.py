#!/usr/bin/env python3
"""Linux memory optimization backend: live stats, cache/swap cleanup, sysctl tuning, and ZRAM."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .runner import build_privileged_cmd, run_sync

SYSCTL_CONF_PATH = Path("/etc/sysctl.d/99-cinammon-addon-memory.conf")


@dataclass
class TopMemoryProcess:
    pid: int
    name: str
    rss_mb: float
    mem_pct: float


@dataclass
class MemoryStatus:
    mem_total_gb: float
    mem_used_gb: float
    mem_avail_gb: float
    mem_cached_gb: float
    mem_used_pct: float
    swap_total_gb: float
    swap_used_gb: float
    swap_used_pct: float
    swappiness: int
    vfs_cache_pressure: int
    zram_installed: bool
    zram_active: bool
    zram_summary: str
    custom_sysctl_exists: bool


def parse_detailed_meminfo(meminfo_text: str) -> dict[str, float]:
    """Parse detailed RAM, cache/buffer, and swap metrics in GiB and percentages."""
    kb: dict[str, int] = {}
    for line in meminfo_text.splitlines():
        if ":" not in line:
            continue
        k, rest = line.split(":", 1)
        toks = rest.strip().split()
        if toks and toks[0].isdigit():
            kb[k.strip()] = int(toks[0])

    gib = 1024.0 * 1024.0
    total = kb.get("MemTotal", 0)
    avail = kb.get("MemAvailable", kb.get("MemFree", 0))
    used = max(0, total - avail)
    cached = kb.get("Cached", 0) + kb.get("Buffers", 0) + kb.get("SReclaimable", 0)

    swap_total = kb.get("SwapTotal", 0)
    swap_free = kb.get("SwapFree", 0)
    swap_used = max(0, swap_total - swap_free)

    return {
        "mem_total_gb": round(total / gib, 2),
        "mem_used_gb": round(used / gib, 2),
        "mem_avail_gb": round(avail / gib, 2),
        "mem_cached_gb": round(cached / gib, 2),
        "mem_used_pct": round((used / total) * 100.0, 1) if total > 0 else 0.0,
        "swap_total_gb": round(swap_total / gib, 2),
        "swap_used_gb": round(swap_used / gib, 2),
        "swap_used_pct": round((swap_used / swap_total) * 100.0, 1) if swap_total > 0 else 0.0,
    }


def parse_top_memory_processes(ps_output: str, limit: int = 8) -> list[TopMemoryProcess]:
    """Parse `ps -eo pid=,comm=,rss=,%mem= --sort=-rss` output."""
    procs: list[TopMemoryProcess] = []
    for line in ps_output.splitlines():
        parts = line.strip().split()
        if len(parts) < 4:
            continue
        try:
            pid = int(parts[0])
            mem_pct = float(parts[-1])
            rss_kb = int(parts[-2])
            name = " ".join(parts[1:-2])
        except ValueError:
            continue
        procs.append(
            TopMemoryProcess(
                pid=pid,
                name=name,
                rss_mb=round(rss_kb / 1024.0, 1),
                mem_pct=round(mem_pct, 1),
            )
        )
        if len(procs) >= limit:
            break
    return procs


def _read_sysctl_int(path: Path, default: int) -> int:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return default


def _is_pkg_installed(pkg: str) -> bool:
    res = run_sync(["dpkg-query", "-W", "-f=${Status}", pkg])
    return res.ok and "install ok installed" in res.stdout


def _detect_zram() -> tuple[bool, str]:
    res = run_sync(["swapon", "--show=NAME,SIZE,USED,PRIO", "--noheadings"])
    if not res.ok:
        return False, "비활성"
    for line in res.stdout.splitlines():
        if "zram" in line:
            parts = line.split()
            if len(parts) >= 3:
                return True, f"활성 ({parts[0]}: {parts[2]} / {parts[1]})"
            return True, f"활성 ({line.strip()})"
    return False, "비활성"


def get_status() -> MemoryStatus:
    try:
        m = parse_detailed_meminfo(Path("/proc/meminfo").read_text(encoding="utf-8"))
    except OSError:
        m = parse_detailed_meminfo("")

    zram_active, zram_summary = _detect_zram()
    return MemoryStatus(
        mem_total_gb=m["mem_total_gb"],
        mem_used_gb=m["mem_used_gb"],
        mem_avail_gb=m["mem_avail_gb"],
        mem_cached_gb=m["mem_cached_gb"],
        mem_used_pct=m["mem_used_pct"],
        swap_total_gb=m["swap_total_gb"],
        swap_used_gb=m["swap_used_gb"],
        swap_used_pct=m["swap_used_pct"],
        swappiness=_read_sysctl_int(Path("/proc/sys/vm/swappiness"), 60),
        vfs_cache_pressure=_read_sysctl_int(Path("/proc/sys/vm/vfs_cache_pressure"), 100),
        zram_installed=_is_pkg_installed("zram-tools"),
        zram_active=zram_active,
        zram_summary=zram_summary,
        custom_sysctl_exists=SYSCTL_CONF_PATH.exists(),
    )


def list_top_memory_processes(limit: int = 8) -> list[TopMemoryProcess]:
    res = run_sync(["ps", "-eo", "pid=,comm=,rss=,%mem=", "--sort=-rss"])
    if not res.ok:
        return []
    return parse_top_memory_processes(res.stdout, limit=limit)


def can_safely_flush_swap(status: Optional[MemoryStatus] = None) -> tuple[bool, str]:
    st = status or get_status()
    if st.swap_used_gb <= 0.0:
        return False, "현재 사용 중인 스왑 메모리가 없습니다."
    if st.mem_avail_gb < st.swap_used_gb + 0.5:
        return (
            False,
            f"여유 RAM({st.mem_avail_gb:.2f} GB)이 스왑 사용량({st.swap_used_gb:.2f} GB) + 0.5 GB보다 적어 안전을 위해 중단합니다.",
        )
    return True, "스왑 회수 가능"


def build_drop_caches_cmd() -> list[str]:
    return build_privileged_cmd("drop-caches")


def build_flush_swap_cmd() -> list[str]:
    return build_privileged_cmd("flush-swap")


def build_apply_sysctl_cmd(swappiness: int, vfs_cache_pressure: int) -> list[str]:
    s = int(swappiness)
    v = int(vfs_cache_pressure)
    if not (0 <= s <= 100):
        raise ValueError(f"swappiness는 0~100 범위여야 합니다: {swappiness}")
    if not (10 <= v <= 200):
        raise ValueError(f"vfs_cache_pressure는 10~200 범위여야 합니다: {vfs_cache_pressure}")
    return build_privileged_cmd("apply-sysctl-memory", str(s), str(v))


def build_reset_sysctl_cmd() -> list[str]:
    return build_privileged_cmd("reset-sysctl-memory")


def build_enable_zram_cmd(percent: int = 50) -> list[str]:
    pct = int(percent)
    if not (10 <= pct <= 100):
        raise ValueError(f"ZRAM 비율은 10~100% 범위여야 합니다: {percent}")
    return build_privileged_cmd("enable-zram", str(pct))


def build_disable_zram_cmd() -> list[str]:
    return build_privileged_cmd("disable-zram")
