#!/usr/bin/env python3
"""Korean & developer font installation, local font import, and Cinnamon font preset manager."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from .runner import build_privileged_cmd, launch_detached, run_sync

USER_FONTS_DIR = Path.home() / ".local" / "share" / "fonts"
FONT_EXTENSIONS = (".ttf", ".otf", ".ttc")

# Cinnamon / GNOME font GSettings targets
SCHEMA_CINNAMON_IFACE = "org.cinnamon.desktop.interface"
SCHEMA_GNOME_IFACE = "org.gnome.desktop.interface"
SCHEMA_WM_PREFS = "org.cinnamon.desktop.wm.preferences"
SCHEMA_NEMO_DESKTOP = "org.nemo.desktop"


@dataclass(frozen=True)
class FontSpec:
    key: str
    display_name: str
    description: str
    source_type: str  # "apt" or "github"
    package_or_repo: str
    install_subdir: str = ""
    family_check: str = ""


@dataclass
class FontStatus:
    spec: FontSpec
    installed: bool
    detail: str


@dataclass
class SystemFontSettings:
    ui_font: str
    document_font: str
    monospace_font: str
    titlebar_font: str
    desktop_font: str


@dataclass(frozen=True)
class FontPreset:
    key: str
    label: str
    ui_family: str
    title_family: str
    mono_family: str
    required_fonts: tuple[str, ...]


FONT_SPECS: tuple[FontSpec, ...] = (
    FontSpec(
        key="pretendard",
        display_name="Pretendard (프리텐다드)",
        description="가장 인기 있는 모던 한글·영문 UI 산세리프 폰트 (GitHub 공식 릴리스)",
        source_type="github",
        package_or_repo="orioncactus/pretendard",
        install_subdir="Pretendard",
        family_check="Pretendard",
    ),
    FontSpec(
        key="d2coding",
        display_name="D2Coding (네이버 개발자 폰트)",
        description="한글 가독성이 뛰어난 대표 고정폭 코딩·터미널 폰트 (GitHub 공식 릴리스)",
        source_type="github",
        package_or_repo="naver/d2codingfont",
        install_subdir="D2Coding",
        family_check="D2Coding",
    ),
    FontSpec(
        key="nanum",
        display_name="나눔글꼴 (Nanum)",
        description="나눔고딕·나눔명조·나눔바른고딕 공식 APT 패키지 (fonts-nanum)",
        source_type="apt",
        package_or_repo="fonts-nanum",
        family_check="NanumGothic",
    ),
    FontSpec(
        key="nanum_coding",
        display_name="나눔고딕코딩 (NanumGothicCoding)",
        description="나눔고딕 기반 한글 고정폭 코딩 폰트 (fonts-nanum-coding)",
        source_type="apt",
        package_or_repo="fonts-nanum-coding",
        family_check="NanumGothicCoding",
    ),
    FontSpec(
        key="noto_cjk",
        display_name="본고딕 / Noto Sans CJK KR",
        description="Google·Adobe 표준 한중일 폰트 패키지 (fonts-noto-cjk)",
        source_type="apt",
        package_or_repo="fonts-noto-cjk",
        family_check="Noto Sans CJK KR",
    ),
    FontSpec(
        key="jetbrains_mono",
        display_name="JetBrains Mono",
        description="개발자용 영문·기호 가독성 특화 고정폭 폰트 (fonts-jetbrains-mono)",
        source_type="apt",
        package_or_repo="fonts-jetbrains-mono",
        family_check="JetBrains Mono",
    ),
    FontSpec(
        key="firacode",
        display_name="Fira Code",
        description="프로그래밍 합자(Ligature) 지원 고정폭 폰트 (fonts-firacode)",
        source_type="apt",
        package_or_repo="fonts-firacode",
        family_check="Fira Code",
    ),
)

FONT_SPECS_BY_KEY: dict[str, FontSpec] = {spec.key: spec for spec in FONT_SPECS}

FONT_PRESETS: tuple[FontPreset, ...] = (
    FontPreset(
        key="pretendard_d2",
        label="Pretendard + D2Coding (모던 한글·개발 추천)",
        ui_family="Pretendard",
        title_family="Pretendard Medium",
        mono_family="D2Coding",
        required_fonts=("pretendard", "d2coding"),
    ),
    FontPreset(
        key="noto_d2",
        label="Noto Sans CJK KR + D2Coding (표준 본고딕)",
        ui_family="Noto Sans CJK KR",
        title_family="Noto Sans CJK KR Medium",
        mono_family="D2Coding",
        required_fonts=("noto_cjk", "d2coding"),
    ),
    FontPreset(
        key="nanum_combo",
        label="나눔고딕 + 나눔고딕코딩",
        ui_family="NanumGothic",
        title_family="NanumGothic Bold",
        mono_family="NanumGothicCoding",
        required_fonts=("nanum", "nanum_coding"),
    ),
    FontPreset(
        key="mint_default",
        label="Linux Mint 기본값 (Ubuntu + DejaVu Sans Mono)",
        ui_family="Ubuntu",
        title_family="Ubuntu Medium",
        mono_family="DejaVu Sans Mono",
        required_fonts=(),
    ),
)


def _is_apt_installed(pkg: str) -> bool:
    res = run_sync(["dpkg-query", "-W", "-f=${Status}", pkg])
    return res.ok and "install ok installed" in res.stdout


def _dir_has_fonts(directory: Path) -> int:
    if not directory.exists():
        return 0
    return sum(
        1
        for p in directory.rglob("*")
        if p.is_file() and p.suffix.lower() in FONT_EXTENSIONS
    )


def _family_in_fc_list(family: str) -> bool:
    if not family or not shutil.which("fc-list"):
        return False
    res = run_sync(["fc-list", f":family={family}", "file"], timeout=10)
    return res.ok and bool(res.stdout.strip())


def get_font_status(font_key: str, user_fonts_dir: Path = USER_FONTS_DIR) -> FontStatus:
    spec = FONT_SPECS_BY_KEY[font_key]
    if spec.source_type == "apt":
        installed = _is_apt_installed(spec.package_or_repo)
        return FontStatus(
            spec=spec,
            installed=installed,
            detail=f"APT ({spec.package_or_repo})" if installed else "미설치",
        )

    target_dir = user_fonts_dir / spec.install_subdir
    count = _dir_has_fonts(target_dir)
    if count > 0:
        return FontStatus(spec=spec, installed=True, detail=f"사용자 폰트 ({count}개 파일)")
    if _family_in_fc_list(spec.family_check):
        return FontStatus(spec=spec, installed=True, detail="시스템에 설치됨")
    return FontStatus(spec=spec, installed=False, detail="미설치")


def _gsettings_get_str(schema: str, key: str, fallback: str = "") -> str:
    try:
        from gi.repository import Gio

        return Gio.Settings.new(schema).get_string(key)
    except Exception:
        res = run_sync(["gsettings", "get", schema, key])
        return res.stdout.strip().strip("'") if res.ok else fallback


def _gsettings_set_str(schema: str, key: str, value: str) -> bool:
    try:
        from gi.repository import Gio

        s = Gio.Settings.new(schema)
        s.set_string(key, value)
        Gio.Settings.sync()
        return True
    except Exception:
        res = run_sync(["gsettings", "set", schema, key, value])
        return res.ok


def get_system_fonts() -> SystemFontSettings:
    return SystemFontSettings(
        ui_font=_gsettings_get_str(SCHEMA_CINNAMON_IFACE, "font-name", "Ubuntu 10"),
        document_font=_gsettings_get_str(SCHEMA_GNOME_IFACE, "document-font-name", "Sans 10"),
        monospace_font=_gsettings_get_str(SCHEMA_GNOME_IFACE, "monospace-font-name", "DejaVu Sans Mono 10"),
        titlebar_font=_gsettings_get_str(SCHEMA_WM_PREFS, "titlebar-font", "Ubuntu Medium 10"),
        desktop_font=_gsettings_get_str(SCHEMA_NEMO_DESKTOP, "font", "Ubuntu 10"),
    )


def apply_font_preset(preset_key: str, size: int = 10) -> tuple[bool, str]:
    preset = next((p for p in FONT_PRESETS if p.key == preset_key), None)
    if preset is None:
        return False, f"알 수 없는 폰트 프리셋입니다: {preset_key}"

    pt = max(7, min(24, int(size)))
    ui_val = f"{preset.ui_family} {pt}"
    title_val = f"{preset.title_family} {pt}"
    mono_val = f"{preset.mono_family} {pt}"

    ok = all(
        [
            _gsettings_set_str(SCHEMA_CINNAMON_IFACE, "font-name", ui_val),
            _gsettings_set_str(SCHEMA_GNOME_IFACE, "document-font-name", ui_val),
            _gsettings_set_str(SCHEMA_GNOME_IFACE, "monospace-font-name", mono_val),
            _gsettings_set_str(SCHEMA_WM_PREFS, "titlebar-font", title_val),
            _gsettings_set_str(SCHEMA_NEMO_DESKTOP, "font", ui_val),
        ]
    )
    if not ok:
        return False, "일부 GSettings 폰트 값을 적용하지 못했습니다."
    return True, f"시스템 폰트 프리셋 적용 완료: UI={ui_val}, 고정폭={mono_val}"


def build_install_apt_font_cmd(font_key: str) -> list[str]:
    spec = FONT_SPECS_BY_KEY[font_key]
    return build_privileged_cmd("install-apt-font", spec.package_or_repo)


def build_remove_apt_font_cmd(font_key: str) -> list[str]:
    spec = FONT_SPECS_BY_KEY[font_key]
    return build_privileged_cmd("remove-apt-font", spec.package_or_repo)


def rebuild_font_cache() -> tuple[bool, str]:
    if not shutil.which("fc-cache"):
        return False, "fc-cache 명령을 찾을 수 없습니다."
    res = run_sync(["fc-cache", "-fv"], timeout=60)
    if not res.ok:
        return False, f"폰트 캐시 갱신 실패: {res.stderr.strip()}"
    return True, "폰트 캐시(fc-cache) 갱신이 완료되었습니다."


def _select_github_zip_asset(release_data: dict, font_key: str) -> Optional[str]:
    assets = release_data.get("assets", [])
    zips = [a for a in assets if str(a.get("name", "")).lower().endswith(".zip")]
    if not zips:
        return None
    if font_key == "pretendard":
        # Prefer standard Pretendard-*.zip (avoid JP/Std-only if full Pretendard exists)
        for a in zips:
            name = str(a.get("name", ""))
            if name.startswith("Pretendard-") and "JP" not in name and "Std" not in name:
                return str(a.get("browser_download_url"))
    if font_key == "d2coding":
        for a in zips:
            name = str(a.get("name", ""))
            if "D2Coding" in name:
                return str(a.get("browser_download_url"))
    return str(zips[0].get("browser_download_url"))


def extract_fonts_from_zip(
    zip_path: Path,
    dest_dir: Path,
    prefer_dir_hint: Optional[str] = None,
) -> list[Path]:
    """Safely extract font files (.ttf/.otf/.ttc) from a zip archive into dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        candidates = [
            info
            for info in zf.infolist()
            if not info.is_dir()
            and Path(info.filename).suffix.lower() in FONT_EXTENSIONS
            and "__MACOSX" not in info.filename
            and not Path(info.filename).name.startswith(".")
        ]

        if prefer_dir_hint:
            preferred = [i for i in candidates if prefer_dir_hint.lower() in i.filename.lower()]
            if preferred:
                candidates = preferred

        for info in candidates:
            base_name = Path(info.filename).name
            if not base_name or "/" in base_name or "\\" in base_name or base_name in (".", ".."):
                continue
            target = (dest_dir / base_name).resolve()
            if target.parent != dest_dir.resolve():
                raise ValueError(f"안전하지 않은 폰트 파일명입니다: {info.filename}")
            with zf.open(info, "r") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(target)
    return extracted


def install_github_font(
    font_key: str,
    user_fonts_dir: Path = USER_FONTS_DIR,
    on_log: Optional[Callable[[str], None]] = None,
) -> tuple[bool, str]:
    """Download the latest GitHub release zip for a Korean font and install to ~/.local/share/fonts."""
    spec = FONT_SPECS_BY_KEY[font_key]
    if spec.source_type != "github":
        return False, f"GitHub 폰트가 아닙니다: {font_key}"

    log = on_log or (lambda _msg: None)
    api_url = f"https://api.github.com/repos/{spec.package_or_repo}/releases/latest"
    log(f"[정보] 최신 릴리스 정보 조회 중: {api_url}")

    req = urllib.request.Request(api_url, headers={"User-Agent": "cinammon-addon/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            release_data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return False, f"GitHub 릴리스 조회 실패: {exc}"

    download_url = _select_github_zip_asset(release_data, font_key)
    if not download_url:
        return False, "릴리스에서 설치 가능한 .zip 폰트 파일을 찾지 못했습니다."

    tag = release_data.get("tag_name", "latest")
    log(f"[정보] {spec.display_name} ({tag}) 다운로드 중: {download_url}")

    with tempfile.TemporaryDirectory(prefix="cinammon-font-") as tmp:
        zip_path = Path(tmp) / "font.zip"
        dl_req = urllib.request.Request(download_url, headers={"User-Agent": "cinammon-addon/0.1"})
        try:
            with urllib.request.urlopen(dl_req, timeout=90) as resp, open(zip_path, "wb") as out:
                shutil.copyfileobj(resp, out)
        except Exception as exc:
            return False, f"폰트 다운로드 실패: {exc}"

        dest_dir = user_fonts_dir / spec.install_subdir
        if dest_dir.exists():
            shutil.rmtree(dest_dir)

        hint = "public/static" if font_key == "pretendard" else "D2CodingAll"
        extracted = extract_fonts_from_zip(zip_path, dest_dir, prefer_dir_hint=hint)
        if not extracted and hint:
            extracted = extract_fonts_from_zip(zip_path, dest_dir, prefer_dir_hint=None)

        if not extracted:
            return False, "압축 파일 안에서 .ttf/.otf/.ttc 폰트 파일을 찾지 못했습니다."

    log(f"[정보] {len(extracted)}개 폰트 파일 복사 완료: {dest_dir}")
    ok_cache, cache_msg = rebuild_font_cache()
    log(f"[정보] {cache_msg}")
    return ok_cache, f"{spec.display_name} ({tag}) 설치 완료 ({len(extracted)}개 파일)"


def remove_github_font(font_key: str, user_fonts_dir: Path = USER_FONTS_DIR) -> tuple[bool, str]:
    spec = FONT_SPECS_BY_KEY[font_key]
    dest_dir = user_fonts_dir / spec.install_subdir
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
        rebuild_font_cache()
        return True, f"{spec.display_name} 사용자 폰트를 제거했습니다: {dest_dir}"
    return True, "제거할 사용자 폰트 디렉터리가 없습니다."


def install_local_font(
    source_path: Path,
    user_fonts_dir: Path = USER_FONTS_DIR,
) -> tuple[bool, str]:
    """Install a local .ttf/.otf/.ttc file, .zip archive, or folder into ~/.local/share/fonts/Custom."""
    src = source_path.expanduser().resolve()
    if not src.exists():
        return False, f"경로가 존재하지 않습니다: {src}"

    dest_dir = user_fonts_dir / "Custom"
    dest_dir.mkdir(parents=True, exist_ok=True)
    installed_count = 0

    if src.is_dir():
        for p in src.rglob("*"):
            if p.is_file() and p.suffix.lower() in FONT_EXTENSIONS:
                shutil.copy2(p, dest_dir / p.name)
                installed_count += 1
    elif src.suffix.lower() == ".zip":
        extracted = extract_fonts_from_zip(src, dest_dir / src.stem)
        installed_count = len(extracted)
    elif src.suffix.lower() in FONT_EXTENSIONS:
        shutil.copy2(src, dest_dir / src.name)
        installed_count = 1
    else:
        return False, "지원하지 않는 파일 형식입니다 (.ttf, .otf, .ttc, .zip 또는 폴더 선택)."

    if installed_count == 0:
        return False, "설치할 폰트 파일(.ttf/.otf/.ttc)을 찾지 못했습니다."

    rebuild_font_cache()
    return True, f"로컬 폰트 {installed_count}개 설치 및 폰트 캐시 갱신 완료 ({dest_dir})"


def open_user_fonts_folder(user_fonts_dir: Path = USER_FONTS_DIR) -> bool:
    user_fonts_dir.mkdir(parents=True, exist_ok=True)
    opener = shutil.which("nemo") or shutil.which("xdg-open")
    if not opener:
        return False
    return launch_detached([opener, str(user_fonts_dir)])
