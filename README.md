<p align="center">
  <img src="assets/cinammon-addon.svg" alt="시나몬 애드온 아이콘" width="84" height="84">
</p>

<h1 align="center">시나몬 애드온 (<code>cinammon-addon</code>)</h1>

<p align="center">
  Linux Mint / Cinnamon <strong>시스템 설정(System Settings)</strong>에 통합되는 한국어·개발자 유틸리티 애드온 모듈 (<code>v0.2.15</code>)
</p>

<p align="center">
  <a href="https://yundo-main.github.io/cinammon-addon/"><b>🌐 다운로드 및 소개 페이지</b></a> ·
  <a href="docs/package-guide.md">📦 패키지 가이드</a> ·
  <a href="https://github.com/yundo-main/cinammon-addon/releases">⬇ 최신 릴리스 (.deb)</a> ·
  <a href="docs/chrome-remote-desktop-manual.md">🖥️ 원격 데스크톱 매뉴얼</a>
</p>

---

단일 환경설정 페이지 안에 **왼쪽 사이드바 메뉴(12개 기능)**와 접이식 도움말·툴팁을 제공하여, Linux Mint(Cinnamon) 초기 세팅부터 일상적인 시스템 관리까지 클릭 몇 번으로 처리할 수 있습니다.

## 주요 기능 (12개 메뉴)

| # | 메뉴 | 핵심 기능 |
|---:|---|---|
| 1 | **한글 설정** | **1~4단계를 순서대로 눌러 완료**: `fcitx5` 설치 → 오른쪽 `Alt` 한영키 지정 → 변환 속도 최적화 → 다시 로그인. 추가 설정: 오른쪽 `Ctrl` 한자키, `Menu` 키(▤) 끄기, 앱 메뉴 한글 입력(`ibus-hangul`), 키 반복 유지·복구 |
| 2 | **단축키 관리** | Windows 호환 프리셋(`Win+Shift+S` 소리 애플릿 충돌 자동 해제 포함, `Win+L`, `Win+R`, `Ctrl+Shift+Esc`), 주요 시스템 단축키 직접 캡처 편집, 사용자 앱·명령 전역 단축키 관리 |
| 3 | **매크로 편집** | 키보드 조합 캡처 + Cinnamon 전역 단축키 동기화, **텍스트 붙여넣기**(한글/멀티라인 클립보드 복원), **키 시퀀스**, **토글 자동 반복 키 입력**(`백스페이스 토글` 프리셋 포함), 명령 실행, `xdotool`/`xclip` 원클릭 설치 |
| 4 | **브라우저** | **Google Chrome** · **Naver Whale** 설치 상태 및 APT 최신 버전 조회, 공식 저장소 기반 설치·업데이트·제거 |
| 5 | **Google Drive** | `rclone` + `systemd --user` 기반 `~/GoogleDrive` 자동 마운트, Nemo 파일 탐색기 사이드바 연동, 부팅 자동 연결 토글 |
| 6 | **원격 데스크톱** | Chrome Remote Desktop Mint 22.x `libxtst6` 호환 자동 설치 + `apt-mark hold`, **현재 화면(`:0`) 실시간 공유 패치**, 부팅 후 자동 재시도·키 반복 복구, **LightDM 자동 로그인 + 자동 화면 잠금** 옵션, 내장 매뉴얼 뷰어 |
| 7 | **작업관리자** | `Ctrl+Shift+Esc` 전역 단축키 연동 및 대상 선택(`시스템 감시`, `Mission Center`, `btop`, `htop`), 도구 원클릭 설치·실행 |
| 8 | **메모리 최적화** | 실시간 RAM·캐시·스왑·ZRAM·`swappiness` 및 TOP 8 프로세스 조회, 원클릭 페이지 캐시 정리(`drop_caches`), 안전 점검 후 스왑 회수, 커널 튜닝(`swappiness=10`) 및 ZRAM(`zstd`) 활성화 |
| 9 | **시스템 오버레이** | 바탕화면 반투명 GTK3+Cairo 위젯으로 **CPU·메모리(미니 그래프)·CPU 온도·디스크(`/`)·배터리 상태(잔량·충전 상태·예상 남은 시간)** 실시간 표시, 드래그 위치 저장, 우클릭 메뉴, 로그인 자동 실행 |
| 10 | **폰트 관리** | **Pretendard**, **D2Coding**(GitHub 최신 릴리스), **나눔글꼴**, **본고딕**, **JetBrains Mono**, **Fira Code** 원클릭 설치, Cinnamon 폰트 프리셋 적용·미리보기, 로컬 폰트(`.ttf`/`.otf`/`.zip`) 설치 |
| 11 | **바탕화면 아이콘** | 주요 앱 원클릭 바로가기 생성, 사용자 지정 프로그램·URL·폴더 바로가기 생성 및 아이콘 지정(`+x` 및 Nemo 신뢰 속성 자동 부여), 목록 관리 |
| 12 | **프로그램 삭제** | **APT(`.deb`)** · **Flatpak** · **로컬 앱** 통합 검색·필터, 핵심 시스템 패키지 삭제 방지 안전장치, 일반 삭제(`remove`)·완전 삭제(`purge`)·미사용 의존성 정리(`autoremove`) |

---

## 설치 방법

### 요구 사항
- **OS**: Linux Mint 22.x (Ubuntu 24.04 기반) / Cinnamon 6.x 테스트 완료
- **필수 패키지**: `python3` (≥ 3.10), `python3-gi`, `python3-xapp`, `python3-cairo`, `cinnamon`, `pkexec`, `curl`

### 1) 1줄 APT 자동 설치 및 자동 업데이트 등록 (가장 추천)

GPG 서명된 GitHub Pages APT 저장소를 등록해 설치합니다. 이후 **Linux Mint 업데이트 관리자(`mintUpdate`)**와 `sudo apt upgrade`로 자동 업데이트됩니다.

```bash
curl -fsSL https://yundo-main.github.io/cinammon-addon/install.sh | sudo bash
```

> 2026년 12월 23일에 서명 키를 새로 만들었습니다. 그 전에 이 방법으로 설치했다면 위 명령을 **한 번만 다시 실행**하세요. 그래야 업데이트를 계속 받을 수 있습니다.

### 2) `.deb` 패키지로 직접 빌드·설치

```bash
# 1. git 설치 (이미 있으면 생략)
sudo apt install -y git
# 2. 홈 폴더에 소스 받기
git clone https://github.com/yundo-main/cinammon-addon.git ~/cinammon-addon
# 3. .deb 만들기
~/cinammon-addon/scripts/build-deb.sh
# 4. 설치
sudo apt install -y ~/cinammon-addon/dist/cinammon-addon_*_all.deb
# 5. 확인 (install ok installed 와 버전이 나오면 완료)
dpkg -s cinammon-addon | grep -E 'Status|Version'
```

- 설치 후 애드온 창이 열려 있었다면 닫았다가 다시 엽니다.
- `N: Download is performed unsandboxed as root ... '_apt'` 문구는 오류가 아닌 안내입니다. `.deb`가 홈 폴더 안에 있어 관리자 권한으로 대신 읽었다는 뜻이며 설치는 정상 진행됩니다.
- 새 버전으로 다시 빌드할 때는 `~/cinammon-addon/dist`의 이전 `.deb`를 먼저 지웁니다.
- 파일 관리자에서 생성된 `.deb` 파일을 더블클릭해 설치하거나 업그레이드할 수도 있습니다.
- 제거: `sudo apt remove cinammon-addon`

### 3) 스크립트로 직접 설치

```bash
# 개발용 심볼릭 링크 설치 (코드 수정 시 즉시 반영)
sudo ./install.sh --dev

# 시스템 복사 설치 (/usr/share/cinammon-addon)
sudo ./install.sh

# 제거
sudo ./uninstall.sh
```

---

## 실행 방법

- **앱 메뉴**: 메뉴에서 **시나몬 애드온** 검색 후 실행
- **시스템 설정**: 앱 메뉴 → **시스템 설정** → 기본 설정 카테고리의 **시나몬 애드온** 선택
- **터미널 단독 실행**:
  ```bash
  cinnamon-settings cinammon_addon
  ```

---

## 프로젝트 구조

```text
.
├── README.md
├── install.sh                           # 모듈 설치 / 심볼릭 링크 스크립트
├── uninstall.sh                         # 모듈 제거 스크립트
├── cs_cinammon_addon.py                 # Cinnamon System Settings 진입점 (Module)
├── assets/
│   └── cinammon-addon.svg               # 시나몬 애드온 전용 SVG 아이콘
├── cinammon_addon/
│   ├── __init__.py                      # 패키지 버전 정의
│   ├── runner.py                        # 비동기 subprocess / pkexec 실행 헬퍼
│   ├── keybindings.py                   # Cinnamon 사용자 지정 전역 단축키(GSettings) 관리
│   ├── hangul.py                        # 한영/한자 XKB, Menu 키 비활성화, X11 키 반복, fcitx5 최적화
│   ├── shortcuts.py                     # 시스템 단축키 · Windows 호환 프리셋 · 사용자 단축키 관리
│   ├── macros.py                        # 매크로 저장 · 동기화 · 실행(텍스트/키/토글 반복/명령) 엔진
│   ├── terminal_paste.py                # 터미널 붙여넣기 특수문자(200~, ~) 방지 (~/.inputrc)
│   ├── browsers.py                      # Chrome / Whale 상태 조회 및 패키지 제어
│   ├── antigravity.py                   # Antigravity IDE 설치 여부 조회 (바탕화면 아이콘용)
│   ├── gdrive.py                        # Google Drive 자동 마운트 (rclone + systemd + Nemo 북마크)
│   ├── crd.py                           # Chrome Remote Desktop 설치 · :0 공유 · LightDM 자동 로그인/잠금
│   ├── taskmgr.py                       # 작업관리자 단축키 및 도구(htop/btop/Mission Center) 관리
│   ├── memory_opt.py                    # 메모리 캐시/스왑 정리, sysctl 튜닝, ZRAM 관리
│   ├── overlay.py                       # CPU · 메모리 · 온도 · 디스크 · 배터리 오버레이 백엔드
│   ├── fonts.py                         # 한글 · 개발 폰트 설치(GitHub/APT/로컬) 및 Cinnamon 프리셋
│   ├── desktop_icons.py                 # 바탕화면 .desktop 바로가기 생성 · 신뢰 설정 · 관리
│   ├── uninstaller.py                   # APT / Flatpak / 로컬 앱 안전 삭제 엔진
│   └── ui/                              # 각 기능별 GTK3 설정 탭 및 공용 위젯
├── docs/
│   ├── index.html                       # GitHub Pages 패키지 설명 · 다운로드 웹 페이지
│   ├── install.sh                       # 1줄 APT 저장소 등록 및 자동 설치 스크립트
│   ├── apt/                             # GPG 서명 GitHub Pages APT 저장소 (InRelease / Packages.gz)
│   ├── icon.svg                         # 웹 페이지용 아이콘
│   ├── package-guide.md                 # .deb 패키지 사양 · 설치 경로 · 보안 가이드
│   ├── chrome-remote-desktop-manual.md  # Chrome Remote Desktop 설치 및 :0 실시간 공유 매뉴얼
│   └── rust-migration-notes.md          # Python vs Rust 전환 검토 및 메모리 비교 기록 (보류)
├── scripts/
│   ├── build-deb.sh                     # Debian (.deb) 배포 패키지 빌드 스크립트
│   ├── publish-apt-repo.sh              # 서명된 GitHub Pages APT 저장소 갱신 스크립트
│   ├── privileged-helper.sh             # pkexec 권한 상승 허용 목록(allowlist) 헬퍼
│   ├── crd-display0.conf                # 현재 화면(:0) 공유용 systemd 설정
│   ├── wait-for-display.sh              # 부팅 시 :0 화면이 준비될 때까지 대기
│   ├── restore-display-env.sh           # 원격 데스크톱 종료 뒤 DISPLAY=:0 복구
│   ├── run-macro.py                     # Cinnamon 단축키가 호출하는 매크로 실행 CLI
│   └── system-overlay.py                # GTK3+Cairo 바탕화면 시스템 모니터 오버레이 위젯
└── tests/
    └── test_backends.py                 # 백엔드 단위 테스트 (27개)
```

---

## 문서 및 테스트

- **웹 다운로드 페이지 (GitHub Pages)**: https://yundo-main.github.io/cinammon-addon/
- **패키지 설명 및 설치 가이드**: [docs/package-guide.md](docs/package-guide.md)
- **Chrome Remote Desktop 상세 매뉴얼**: [docs/chrome-remote-desktop-manual.md](docs/chrome-remote-desktop-manual.md)
- **단위 테스트 실행**:
  ```bash
  python3 -m unittest discover -s tests -v
  ```

## 주요 변경 이력

- **`v0.2.15`**: 터미널 붙여넣기 앞에 `200~`가 남는 경우도 방지
- **`v0.2.13`**: 재부팅하면 **현재 화면(`:0`) 공유가 풀리던 문제 수정**(화면이 준비될 때까지 원격 서비스 대기)
- **`v0.2.12`**: 한영키 최적화 메뉴를 **한글 설정**으로 바꾸고 1~4단계 순서로 재구성
- **`v0.2.11`**: 원격 데스크톱 시작·재시작·중지 뒤 **터미널이 안 열리던 문제 수정**(`DISPLAY` 자동 복구), 단축키 관리에 **터미널 붙여넣기 물결(`~`) 방지** 스위치 추가
- **`v0.2.10`**: **Antigravity IDE 탭 삭제** (공식 APT 저장소가 구버전 1.x만 제공)
- **`v0.2.9`**: **Antigravity IDE 탭에 공식 APT 저장소(`antigravity-debian`) 원클릭 설치·업데이트·제거 및 최신 버전 조회** 기능 추가
- **`v0.2.8`**: 시스템 오버레이 배터리 문구 명확화(`완충 N분` / `남음 N시간 N분` / `전원 연결`) 및 `upower` 남은 시간 폴백 추가
- **`v0.2.7`**: 앱 이름을 **시나몬 애드온**으로 통일, 전용 SVG 아이콘([assets/cinammon-addon.svg](assets/cinammon-addon.svg)) 추가 및 `.deb`/설치 스크립트 반영
- **`v0.2.6`**: 원격 데스크톱 탭에 **부팅 직후 원격 접속 설정**(LightDM 자동 로그인 + 로그인 직후 자동 화면 잠금) 옵션 추가
- **`v0.2.5`**: X11 키 길게 누르기 반복(`Auto Repeat`, `xset r on`) 상태 점검·즉시 복구·로그인 자동 복구 및 CRD `:0` 부팅 후 자동 재시도(`display0-restart.conf`) 추가
- **`v0.2.4`**: 매크로 편집기에 **토글 자동 반복 키 입력(`repeat`)** 유형 및 `백스페이스 토글` 프리셋 추가
- **`v0.2.3`**: 바탕화면 시스템 오버레이에 **배터리 상태**(잔량·충전 상태·예상 남은 시간, `BAT*`/`CMB0` 호환) 표시 추가
- **`v0.2.2`**: 한영키 최적화 탭에 **오른쪽 `Menu` 키(▤) 비활성화** 토글 추가
- **`v0.2.1`**: `fcitx5` 설치 완료 시 `im-config -n fcitx5` 자동 전환 및 즉시 시작 지원

## 라이선스

MIT License
