# 시나몬 애드온 (`cinammon-addon`) 패키지 설명 및 다운로드 가이드

Linux Mint 22.x (Cinnamon 6.x)용 통합 환경설정 애드온 **`.deb` 패키지**의 다운로드, 설치, 내부 구성 및 제거 안내 문서입니다.

- **웹 다운로드 페이지 (GitHub Pages)**: https://yundo-main.github.io/cinammon-addon/
- **GitHub Releases**: https://github.com/yundo-main/cinammon-addon/releases
- **최신 `.deb` 직접 다운로드**: https://github.com/yundo-main/cinammon-addon/releases/latest/download/cinammon-addon_0.2.15_all.deb

---

## 1. 패키지 사양

| 항목 | 내용 |
|---|---|
| 패키지명 | `cinammon-addon` |
| 현재 버전 | `0.2.15` |
| 아키텍처 | `all` (순수 Python 3 + GTK 3, x86_64 / ARM 무관) |
| 패키지 크기 | 약 75 KB |
| 필수 의존성 | `python3 (>= 3.10)`, `python3-gi`, `python3-xapp`, `python3-cairo`, `cinnamon`, `pkexec \| policykit-1`, `curl` |
| 권장 패키지 | `xdotool`, `xclip`, `rclone`, `fuse3`, `flatpak` *(각 기능 탭에서 원클릭 설치 가능)* |
| 라이선스 | MIT License |

---

## 2. 다운로드 및 설치 방법

### 방법 A: 1줄 APT 자동 설치 및 자동 업데이트 등록 (가장 추천)

GPG 서명된 공식 GitHub Pages APT 저장소를 등록해 설치합니다. 설치 이후부터는 **Linux Mint 업데이트 관리자(`mintUpdate`)**와 `sudo apt upgrade`로 자동 업데이트됩니다.

```bash
curl -fsSL https://yundo-main.github.io/cinammon-addon/install.sh | sudo bash
```

> 2026년 12월 23일에 서명 키를 새로 만들었습니다. 그 전에 이 방법으로 설치했다면 위 명령을 **한 번만 다시 실행**하세요. 그래야 업데이트를 계속 받을 수 있습니다.

**수동으로 APT 저장소 등록하기**
```bash
curl -fsSL https://yundo-main.github.io/cinammon-addon/apt/cinammon-addon.gpg | sudo tee /usr/share/keyrings/cinammon-addon-archive-keyring.gpg > /dev/null
echo "deb [signed-by=/usr/share/keyrings/cinammon-addon-archive-keyring.gpg] https://yundo-main.github.io/cinammon-addon/apt stable main" | sudo tee /etc/apt/sources.list.d/cinammon-addon.list
sudo apt update && sudo apt install -y cinammon-addon
```

### 방법 B: 릴리스 `.deb` 다운로드 후 설치

1. [GitHub Releases](https://github.com/yundo-main/cinammon-addon/releases/latest)에서 `cinammon-addon_0.2.15_all.deb`를 다운로드합니다.
2. 파일 관리자에서 더블클릭해 패키지 설치 창에서 설치하거나 터미널에서 설치합니다:
   ```bash
   sudo apt install -y ~/다운로드/cinammon-addon_0.2.15_all.deb
   ```

### 방법 C: GitHub 소스에서 직접 `.deb` 빌드

1. `git`을 설치합니다. (이미 있으면 건너뜁니다)
   ```bash
   sudo apt install -y git
   ```
2. 홈 폴더에 소스를 받습니다.
   ```bash
   git clone https://github.com/yundo-main/cinammon-addon.git ~/cinammon-addon
   ```
3. `.deb` 파일을 만듭니다.
   ```bash
   ~/cinammon-addon/scripts/build-deb.sh
   ```
4. 만들어진 파일을 설치합니다.
   ```bash
   sudo apt install -y ~/cinammon-addon/dist/cinammon-addon_*_all.deb
   ```

새 버전으로 다시 빌드할 때는 3번 전에 이전 파일을 지웁니다.
```bash
rm -f ~/cinammon-addon/dist/cinammon-addon_*_all.deb
```

### 설치 확인 (공통)

1. 아래 명령에서 `install ok installed`와 버전이 나오면 설치된 것입니다.
   ```bash
   dpkg -s cinammon-addon | grep -E 'Status|Version'
   ```
2. 애드온 창이 열려 있었다면 닫았다가 다시 엽니다.

> `N: Download is performed unsandboxed as root ... '_apt'` 문구는 오류가 아닌 안내입니다. `.deb`가 홈 폴더 안에 있어 관리자 권한으로 대신 읽었다는 뜻이며 설치는 정상 진행됩니다.

### 업그레이드 및 제거

```bash
# APT 저장소 등록 시 자동 업그레이드
sudo apt update && sudo apt upgrade

# 패키지 제거 (사용자 설정 ~/.config/cinammon-addon 은 유지)
sudo apt remove cinammon-addon
```

---

## 3. 설치되는 파일 경로

| 경로 | 역할 |
|---|---|
| `/usr/share/cinammon-addon/` | 애드온 Python 패키지, 헬퍼 스크립트, 내장 매뉴얼 |
| `/usr/share/cinnamon/cinnamon-settings/modules/cs_cinammon_addon.py` | Cinnamon 시스템 설정 모듈 심볼릭 링크 |
| `/usr/share/applications/cinammon-addon.desktop` | 앱 메뉴 바로가기 (**시나몬 애드온**) |
| `/usr/share/icons/hicolor/scalable/apps/cinammon-addon.svg` | 전용 벡터(SVG) 앱 아이콘 |
| `/usr/share/pixmaps/cinammon-addon.svg` | 구형 아이콘 조회 폴백 |

### 사용자 데이터 경로 (홈 폴더)

| 경로 | 용도 |
|---|---|
| `~/.config/cinammon-addon/macros.json` | 저장된 매크로 목록 |
| `~/.config/cinammon-addon/overlay.json` | 바탕화면 시스템 오버레이 설정(위치·투명도·표시 항목) |
| `~/.config/autostart/cinammon-addon-*.desktop` | 오버레이·Menu 키 비활성화·키 반복 복구·자동 화면 잠금 로그인 자동실행 |

---

## 4. 권한 및 보안 설계

- 일반 UI 조회·GSettings·매크로·오버레이·바탕화면 아이콘은 **관리자 권한 없이** 사용자 권한으로 동작합니다.
- APT 패키지 설치/제거, ZRAM/`sysctl` 튜닝, Chrome Remote Desktop `:0` 패치, LightDM 자동 로그인 등 루트 권한이 필요한 작업만 `pkexec`를 통해 허용 목록(allowlist) 스크립트(`/usr/share/cinammon-addon/scripts/privileged-helper.sh`)로 실행되며, 모든 사용자 입력값은 정규식 검증 후 처리됩니다.

---

## 5. 실행 방법

- **앱 메뉴**: `시나몬 애드온` 검색 후 실행
- **시스템 설정**: `시스템 설정 → 기본 설정 → 시나몬 애드온`
- **터미널**:
  ```bash
  cinnamon-settings cinammon_addon
  ```
