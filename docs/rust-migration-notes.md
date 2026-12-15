# Python → Rust 전환 검토 및 메모리 비교 기록 (보류)

- **작성일**: 2026-12-16
- **상태**: **보류 (On Hold)** — 현행 Python + GTK3 구조 유지
- **목적**: `cinammon-addon`을 Python에서 Rust 기반으로 전환할 경우의 기술적 제약, 실제 메모리 절감 폭, 구현 전략을 기록하여 향후 재검토 시 기준으로 활용

---

## 1. 아키텍처 제약 사항

- Linux Mint의 `cinnamon-settings`(`/usr/share/cinnamon/cinnamon-settings/cinnamon-settings.py`)는 **Python 3 + GTK 3** 앱이며, `cs_*.py` 모듈을 동적으로 import하여 `SettingsWidgets.SidePage` / `xapp.GSettingsWidgets.SettingsPage`를 로드합니다.
- 따라서 **시스템 설정 창 내부에 직접 통합되는 모듈**을 유지하려면 진입점은 Python이 필수이며, 완전한 순수 Rust로 전환할 경우 **독립 실행 앱** 형태로 구조를 변경해야 합니다.

---

## 2. 실제 메모리 측정 결과 (Linux Mint 22.3 / 8 GB RAM 실측)

- **설정 창(`시나몬 애드온`)**: 창을 닫으면 프로세스 종료 → **평소 상주 RAM `0 MB`**
- **바탕화면 시스템 오버레이(`scripts/system-overlay.py`)** — 유일한 상시 실행 프로세스:
  - `RSS`: `56.2 MB` *(GTK3·Cairo·Pango 등 공유 라이브러리 중복 합산)*
  - **`PSS` (실제 시스템 RAM 점유량)**: **`25.4 MB`** *(전체 8 GB RAM의 약 `0.3%`)*
  - `Private_Dirty` (순수 프로세스 전용 RAM): **`18.7 MB`**

---

## 3. 구현 방식별 비교

| 구현 방식 | 예상 실질 RAM (`PSS`) | 현재 대비 절감 | 패키지 크기 / 빌드 | 특징 및 트레이드오프 |
|---|---:|---:|---|---|
| **현행 (Python + GTK3)** | **~25 MB** | 기준 | `all`, ~88 KB (1초) | Cinnamon 테마 100% 일체감, 빠른 기능 추가·수정 |
| **Rust + GTK3/4 (`gtk-rs`)** | **~8~12 MB** | ~13~17 MB | 아키텍처별 5~15 MB | Python/PyGObject 오버헤드 제거, 컴파일 시간 증가 |
| **Rust + 순수 X11 (`x11rb` + `cairo`/`tiny-skia`)** | **~3~6 MB** | **~20 MB** | 아키텍처별 2~5 MB | GTK까지 제거한 극초경량, X11 렌더링 직접 구현 필요 |
| **Rust + Tauri (WebKitGTK)** | **~60~120 MB** | **오히려 증가** | 아키텍처별 8~15 MB | 웹 기반 UI 자유도 높으나 웹뷰 엔진 RAM 소모 큼 |

---

## 4. 보류 사유 및 향후 재검토 방향

1. **현행 보류 이유**
   - 13개 설정 탭 대부분이 `apt`, `gsettings`, `systemctl`, `rclone`, `xmodmap`, `pkexec` 등 외부 시스템 명령을 호출하므로 언어 전환에 따른 체감 속도 차이가 크지 않음.
   - 설정 창은 닫아두면 `0 MB`이고, 상시 실행되는 오버레이의 실질 점유량도 `25 MB`(`0.3%`) 수준이라 전체 재작성 대비 메모리 절감 가성비가 낮음.
2. **향후 전환 시 권장 전략 (하이브리드)**
   - 전체를 재작성하기보다, 상시 실행되는 **`system-overlay` 단일 컴포넌트만 Rust(순수 X11 또는 `gtk-rs`)로 교체**하는 하이브리드 방식이 가장 효율적.
   - `cinnamon-settings` 통합과 13개 설정 UI·테스트 자산은 그대로 유지하면서 상시 메모리만 `25 MB → 3~10 MB` 수준으로 절감 가능.
