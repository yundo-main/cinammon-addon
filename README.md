# Cinnamon 한국어 유틸리티 환경설정 애드온 (`cinammon-addon`)

Linux Mint / Cinnamon 데스크톱의 **시스템 설정(System Settings)**에 통합되는 커스텀 설정 모듈(`cs_cinammon_addon.py`)입니다.  
단일 환경설정 페이지 안에 **왼쪽 사이드바 메뉴(13개 기능)**와 접이식 도움말·툴팁으로 한국어 사용자와 개발자에게 필요한 핵심 기능을 제공합니다.

## 주요 기능

1. **한영키 최적화 (`한영키` 탭)**
   - 오른쪽 `Alt` → 한영키(`korean:ralt_hangul`), 오른쪽 `Ctrl` → 한자키(`korean:rctrl_hanja`) XKB 매핑 및 즉시 반영(`setxkbmap` + GSettings)
   - 오른쪽 `Menu` 키(▤ 우클릭 메뉴 키, `keycode 135`) 원클릭 비활성화 및 복원 (즉시 반영 + 로그인 자동적용)
   - X11 키 길게 누르기 연속 입력(`Auto Repeat`, `xset r on`) 상태 점검, 즉시 복구 및 로그인 자동 복구 지원
   - `fcitx5` 및 `fcitx4` 한영 전환 지연·중복 트리거 최적화 (단일 `Hangul` 트리거, 전환 팝업 비활성화, 프리로드 활성화, 자동 설정 백업)
   - `fcitx5 + fcitx5-hangul` 원클릭 설치 시 `im-config` 기본 입력기 자동 전환 및 즉시 재시작

2. **브라우저 설치·업데이트 (`브라우저` 탭)**
   - **Google Chrome**(`google-chrome-stable`) 및 **Naver Whale**(`naver-whale-stable`) 설치 여부, 현재 버전, APT 최신 후보 버전 실시간 조회
   - 공식 `.deb` 패키지 기반 설치(공식 APT 저장소 자동 등록), 원클릭 업데이트, 제거 지원

3. **Antigravity IDE 로컬 설치 (`Antigravity IDE` 탭)**
   - 로컬 `.deb`, `.tar.gz`/`.tar.xz`, `.zip`, `.AppImage`, 실행 파일 또는 압축 해제된 폴더에서 설치
   - 앱 메뉴 바로가기(`~/.local/share/applications/antigravity-ide.desktop`) 자동 등록·갱신, 빠른 실행 및 로컬 설치 제거

4. **Google Drive (`Google Drive` — 탐색기 연동)**
   - Google 계정 연결 후 클릭 한 번으로 `~/GoogleDrive` 자동 마운트 + Nemo 파일 탐색기 왼쪽 사이드바(`Google Drive`) 자동 등록
   - 로그인 시 자동 연결 토글, 탐색기에서 바로 열기, 연결 해제 지원

5. **작업관리자 (`작업관리자` 탭)**
   - `Ctrl + Shift + Esc` 전역 단축키 원클릭 등록·해제 및 실행 대상 선택(`gnome-system-monitor`, `Mission Center`, `btop`, `htop`)
   - 기본 **시스템 감시** 바로 실행, 터미널 작업관리자(`htop`, `btop`) 설치·실행, **Mission Center**(Flatpak, Windows 11 스타일 + GPU 모니터링) 설치·실행·제거

6. **매크로키 편집기 (`매크로` 탭)**
   - 키보드 조합 직접 캡처(단축키 입력 버튼) 및 Cinnamon 전역 단축키(`org.cinnamon.desktop.keybindings`) 자동 동기화
   - **텍스트 붙여넣기**, **키 시퀀스**, **토글 자동 반복 키 입력**(`백스페이스 토글 추가` 원클릭 프리셋 포함: 한 번 누르면 계속 삭제, 다시 누르면 정지), **명령어 실행** 지원
   - **텍스트 붙여넣기**(한글/영문/멀티라인 클립보드 자동 복원 지원), **키 조합 시퀀스**(`ctrl+a, delay:100, ctrl+c` 등), **명령어/앱 실행** 지원
   - `~/.config/cinammon-addon/macros.json` 저장, 즉시 테스트 실행, `xdotool` + `xclip` 원클릭 설치

7. **폰트 관리 (`폰트` 탭)**
   - **Pretendard**, **D2Coding** (GitHub 공식 릴리스 최신 자동 설치) 및 **나눔글꼴**, **나눔고딕코딩**, **본고딕(Noto Sans CJK KR)**, **JetBrains Mono**, **Fira Code** (APT) 원클릭 설치·제거
   - Cinnamon 시스템 폰트 추천 프리셋 원클릭 적용(실시간 한글/코딩 미리보기, 크기 조절, Linux Mint 기본값 복원)
   - 로컬 `.ttf`/`.otf`/`.ttc`/`.zip` 파일 및 폴더 직접 설치, `fc-cache` 캐시 갱신, 사용자 폰트 폴더 열기

8. **바탕화면 아이콘 (`바탕화면 아이콘`)**
   - 주요 앱(애드온, Chrome, Whale, Antigravity IDE, Google Drive 폴더, 시스템 감시) 및 설치된 전체 앱 목록에서 원클릭 바탕화면 바로가기 생성
   - 사용자 지정 **프로그램/명령어**, **웹사이트/웹앱(URL)**, **폴더** 바로가기 직접 생성 및 아이콘 이미지 지정 (`+x` 실행 권한 및 Nemo 신뢰 속성 `metadata::trusted` 자동 부여)
   - 현재 바탕화면 아이콘 목록 조회, 실행, 삭제 및 바탕화면 폴더 열기

9. **프로그램 삭제 (`프로그램 삭제`)**
   - **APT (`.deb`)**, **Flatpak**, **로컬 앱(`~/.local/share/applications`)** 통합 조회 및 실시간 검색·유형 필터
   - 핵심 시스템/Cinnamon 패키지 삭제 방지 안전장치 및 삭제 전 확인 대화상자 제공
   - 일반 삭제(`remove`), 설정까지 완전 삭제(`purge`), 미사용 의존성 정리(`autoremove`) 지원

10. **단축키 관리 (`단축키 관리`)**
    - **Windows 호환 추천 단축키** 원클릭 ON/OFF (`Win+Shift+S` 영역 캡처 클립보드 + 소리 애플릿 충돌 자동 해제, `Win+L` 화면 잠금, `Win+R` 실행 창, `Ctrl+Shift+Esc` 작업관리자)
    - 주요 시스템 단축키(스크린샷·터미널·탐색기·잠금·바탕화면 보기) 키 조합 직접 캡처 편집 및 기본값 복원
    - 사용자 지정 앱·명령어 전역 단축키 추가·수정·삭제 (`org.cinnamon.desktop.keybindings` 즉시 반영)

11. **시스템 오버레이 (`시스템 오버레이`)**
    - 바탕화면에 실시간 **CPU·메모리 사용률·미니 그래프·CPU 온도·디스크(`/`)·배터리 상태(잔량·충전 상태·예상 남은 시간)**를 반투명 GTK3+Cairo 위젯으로 표시
    - 마우스 드래그 위치 저장, 우클릭 메뉴(위치 잠금·항상 위/바탕화면 고정 전환·설정 열기), 투명도·갱신 주기·로그인 시 자동 실행 설정 지원

12. **메모리 최적화 (`메모리 최적화`)**
    - 실시간 RAM·페이지 캐시·스왑·ZRAM·`swappiness` 현황 및 메모리 사용량 TOP 8 프로세스 표시
    - 원클릭 **페이지 캐시 정리(`drop_caches`)**, 안전 점검 후 **스왑 → RAM 회수**
    - 영구 커널 튜닝(`vm.swappiness=10`, `vm.vfs_cache_pressure=50`) 및 **ZRAM(`zram-tools`, zstd)** 압축 스왑 원클릭 설치·활성화

13. **원격 데스크톱 (`원격 데스크톱` — Chrome Remote Desktop)**
    - Linux Mint 22.x `libxtst6 (>= 2:1.2.5)` 의존성 자동 호환 리패키징 설치 + `apt-mark hold` + `Xwrapper` 설정
    - 별도 가상 세션(`:20`) 대신 **현재 실제 모니터 화면(`DISPLAY=:0`) 직접 실시간 공유 패치** 및 원본 복원 지원
    - `systemd` 서비스 제어, Google Headless 등록 페이지 바로 열기, 내장 매뉴얼 뷰어 ([chrome-remote-desktop-manual.md](docs/chrome-remote-desktop-manual.md))

## `.deb` 패키지 빌드 및 배포

다른 Linux Mint PC에서도 더블클릭(GDebi) 또는 `apt`로 바로 설치할 수 있는 `.deb` 패키지를 빌드할 수 있습니다.

```bash
./scripts/build-deb.sh
sudo apt install -y ./dist/cinammon-addon_0.2.5_all.deb
```

## 요구 사항

- Linux Mint 22.x / Cinnamon 데스크톱 환경 (Cinnamon 6.x 테스트 완료)
- Python 3, GTK 3 (`python3-gi`), `python3-xapp`, `pkexec`, `curl`

## 설치 방법

### 1) 개발용 설치 (심볼릭 링크 방식, 추천)

작업 폴더의 코드를 수정하면 즉시 `cinnamon-settings`에 반영됩니다.

```bash
sudo ./install.sh --dev
```

### 2) 시스템 설치 (복사 방식)

`/usr/share/cinammon-addon`에 파일을 복사해 설치합니다.

```bash
sudo ./install.sh
```

### 제거

```bash
sudo ./uninstall.sh
```

## 실행 방법

- **시스템 설정 전체 실행**: 앱 메뉴 → **시스템 설정** → 기본 설정 카테고리의 **한국어 유틸리티 애드온** 선택
- **이 모듈만 단독 실행**:
  ```bash
  cinnamon-settings cinammon_addon
  ```

## 프로젝트 구조

```text
.
├── README.md
├── install.sh                         # 환경설정 모듈 설치/심볼릭 링크 스크립트
├── uninstall.sh                       # 모듈 제거 스크립트
├── cs_cinammon_addon.py               # Cinnamon System Settings 진입점 (Module)
├── cinammon_addon/
│   ├── __init__.py
│   ├── runner.py                      # 비동기 subprocess / pkexec 실행 헬퍼
│   ├── keybindings.py                 # Cinnamon 사용자 지정 전역 단축키(GSettings) 관리
│   ├── shortcuts.py                   # 시스템 단축키·Windows 호환 프리셋·사용자 단축키 관리
│   ├── hangul.py                      # 한영키 XKB 매핑 및 fcitx4/5 최적화 로직
│   ├── browsers.py                    # Chrome / Whale 상태 확인 및 패키지 제어
│   ├── antigravity.py                 # Antigravity IDE 로컬 설치 및 .desktop 관리
│   ├── gdrive.py                      # Google Drive 자동 마운트(rclone + systemd + Nemo 북마크)
│   ├── crd.py                         # Chrome Remote Desktop Mint 호환 설치·:0 패치·서비스 관리
│   ├── taskmgr.py                     # 작업관리자 단축키 및 도구(htop/btop/Mission Center) 관리
│   ├── memory_opt.py                  # 메모리 캐시/스왑 정리, sysctl 튜닝, ZRAM 관리
│   ├── overlay.py                     # CPU·메모리·온도 바탕화면 오버레이 설정·메트릭·프로세스 관리
│   ├── macros.py                      # 매크로 저장/동기화/실행 엔진
│   ├── fonts.py                       # 한글·개발 폰트 설치(GitHub/APT/로컬) 및 Cinnamon 프리셋 관리
│   ├── desktop_icons.py               # 바탕화면 .desktop 바로가기 생성/복사/신뢰 설정/관리
│   ├── uninstaller.py                 # APT/Flatpak/로컬 앱 안전 삭제 엔진
│   └── ui/
│       ├── widgets.py                 # 공용 GTK3 위젯 (StatusRow, ActionRow, LogConsole, ShortcutCaptureButton)
│       ├── tab_hangul.py              # 한영키 최적화
│       ├── tab_shortcuts.py           # 단축키 관리
│       ├── tab_macros.py              # 매크로 편집
│       ├── tab_browsers.py            # 브라우저
│       ├── tab_antigravity.py         # Antigravity IDE
│       ├── tab_gdrive.py              # Google Drive (rclone 자동 마운트)
│       ├── tab_crd.py                 # 원격 데스크톱 (Chrome Remote Desktop)
│       ├── tab_taskmgr.py             # 작업관리자
│       ├── tab_memory.py              # 메모리 최적화
│       ├── tab_overlay.py             # 시스템 오버레이
│       ├── tab_fonts.py               # 폰트 관리
│       ├── tab_desktop_icons.py       # 바탕화면 아이콘
│       └── tab_uninstaller.py         # 프로그램 삭제
├── docs/
│   └── chrome-remote-desktop-manual.md # Chrome Remote Desktop 설치 및 :0 실시간 공유 매뉴얼
├── scripts/
│   ├── build-deb.sh                   # Debian (.deb) 배포 패키지 빌드 스크립트
│   ├── privileged-helper.sh           # pkexec 권한 상승 허용 목록(allowlist) 헬퍼
│   ├── run-macro.py                   # Cinnamon 단축키가 호출하는 매크로 실행 CLI
│   └── system-overlay.py              # GTK3+Cairo 바탕화면 CPU·메모리 오버레이 위젯
└── tests/
    └── test_backends.py               # 백엔드 단위 테스트
```

## 테스트 실행

```bash
python3 -m unittest discover -s tests -v
```

## 라이선스

MIT License
