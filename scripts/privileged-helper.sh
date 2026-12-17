#!/usr/bin/env bash
# Allowlisted privileged helper invoked via pkexec from cs_cinammon_addon.py.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export LC_ALL=C.UTF-8

ACTION="${1:-}"
shift || true

TMP_FILES=()
cleanup() {
    for f in "${TMP_FILES[@]:-}"; do
        [[ -n "$f" && -e "$f" ]] && rm -f "$f"
    done
}
trap cleanup EXIT

download_and_install_deb() {
    local url="$1"
    local label="$2"
    local tmp_deb
    tmp_deb="$(mktemp /tmp/cinammon-addon-XXXXXX.deb)"
    TMP_FILES+=("$tmp_deb")

    echo "[정보] ${label} 공식 패키지 다운로드 중..."
    curl -fL --retry 3 --connect-timeout 15 -o "$tmp_deb" "$url"

    echo "[정보] 패키지 목록 갱신 및 ${label} 설치 중..."
    apt-get update
    apt-get install -y "$tmp_deb"
    echo "[완료] ${label} 설치가 완료되었습니다."
}

case "$ACTION" in
    install-fcitx5)
        echo "[정보] APT 저장소 갱신 중..."
        apt-get update
        echo "[정보] fcitx5 및 한글 입력기 패키지 설치 중..."
        apt-get install -y \
            fcitx5 \
            fcitx5-hangul \
            fcitx5-config-qt \
            fcitx5-frontend-gtk3 \
            fcitx5-frontend-gtk4 \
            fcitx5-frontend-qt5 \
            fcitx5-frontend-qt6 \
            im-config
        echo "[완료] fcitx5 + fcitx5-hangul 설치가 완료되었습니다."
        ;;

    install-chrome)
        download_and_install_deb \
            "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb" \
            "Google Chrome"
        ;;

    update-chrome)
        echo "[정보] Google Chrome 업데이트 확인 및 적용 중..."
        apt-get update
        apt-get install -y --only-upgrade google-chrome-stable
        echo "[완료] Google Chrome 업데이트가 완료되었습니다."
        ;;

    remove-chrome)
        echo "[정보] Google Chrome 제거 중..."
        apt-get remove -y google-chrome-stable
        echo "[완료] Google Chrome 제거가 완료되었습니다."
        ;;

    install-whale)
        download_and_install_deb \
            "https://installer-whale.pstatic.net/downloads/installers/naver-whale-stable_amd64.deb" \
            "Naver Whale"
        ;;

    update-whale)
        echo "[정보] Naver Whale 업데이트 확인 및 적용 중..."
        apt-get update
        apt-get install -y --only-upgrade naver-whale-stable
        echo "[완료] Naver Whale 업데이트가 완료되었습니다."
        ;;

    remove-whale)
        echo "[정보] Naver Whale 제거 중..."
        apt-get remove -y naver-whale-stable
        echo "[완료] Naver Whale 제거가 완료되었습니다."
        ;;

    install-local-deb)
        DEB_PATH="${1:-}"
        if [[ -z "$DEB_PATH" || ! -f "$DEB_PATH" ]]; then
            echo "[오류] 유효한 .deb 파일이 아닙니다: $DEB_PATH" >&2
            exit 1
        fi
        if [[ "${DEB_PATH##*.}" != "deb" ]]; then
            echo "[오류] .deb 확장자 파일만 설치할 수 있습니다: $DEB_PATH" >&2
            exit 1
        fi
        echo "[정보] 로컬 .deb 패키지 설치 중: $DEB_PATH"
        apt-get update
        apt-get install -y "$DEB_PATH"
        echo "[완료] 로컬 .deb 패키지 설치가 완료되었습니다."
        ;;

    install-antigravity-apt)
        echo "[정보] Google Antigravity 공식 APT 서명 키 등록 중..."
        mkdir -p /etc/apt/keyrings
        curl -fsSL --retry 3 --connect-timeout 15 \
            "https://us-central1-apt.pkg.dev/doc/repo-signing-key.gpg" \
            | gpg --dearmor --yes -o /etc/apt/keyrings/antigravity-repo-key.gpg
        chmod 644 /etc/apt/keyrings/antigravity-repo-key.gpg

        echo "[정보] Google Antigravity 공식 APT 저장소 등록 중..."
        cat <<'EOF' > /etc/apt/sources.list.d/antigravity.list
deb [signed-by=/etc/apt/keyrings/antigravity-repo-key.gpg] https://us-central1-apt.pkg.dev/projects/antigravity-auto-updater-dev/ antigravity-debian main
EOF
        chmod 644 /etc/apt/sources.list.d/antigravity.list

        echo "[정보] 패키지 목록 갱신 및 Antigravity 설치 중..."
        apt-get update
        apt-get install -y antigravity
        echo "[완료] Google Antigravity APT 설치 및 자동 업데이트 저장소 등록이 완료되었습니다."
        ;;

    update-antigravity-apt)
        if [[ ! -f /etc/apt/sources.list.d/antigravity.list && ! -f /etc/apt/sources.list.d/antigravity.sources ]]; then
            echo "[정보] Antigravity APT 저장소가 없어 먼저 등록합니다..."
            mkdir -p /etc/apt/keyrings
            curl -fsSL --retry 3 --connect-timeout 15 \
                "https://us-central1-apt.pkg.dev/doc/repo-signing-key.gpg" \
                | gpg --dearmor --yes -o /etc/apt/keyrings/antigravity-repo-key.gpg
            chmod 644 /etc/apt/keyrings/antigravity-repo-key.gpg
            cat <<'EOF' > /etc/apt/sources.list.d/antigravity.list
deb [signed-by=/etc/apt/keyrings/antigravity-repo-key.gpg] https://us-central1-apt.pkg.dev/projects/antigravity-auto-updater-dev/ antigravity-debian main
EOF
            chmod 644 /etc/apt/sources.list.d/antigravity.list
        fi
        echo "[정보] Google Antigravity 최신 버전 확인 및 업데이트 중..."
        apt-get update
        apt-get install -y --only-upgrade antigravity || apt-get install -y antigravity
        echo "[완료] Google Antigravity 업데이트가 완료되었습니다."
        ;;

    remove-antigravity-apt)
        echo "[정보] Google Antigravity (APT 패키지) 제거 중..."
        apt-get remove -y antigravity
        echo "[완료] Google Antigravity 제거가 완료되었습니다."
        ;;

    install-rclone)
        echo "[정보] rclone 및 fuse3 설치 중..."
        apt-get update
        apt-get install -y rclone fuse3
        echo "[완료] rclone 및 fuse3 설치가 완료되었습니다."
        ;;

    install-taskmgr-tools)
        echo "[정보] 터미널 작업관리자(htop, btop) 설치 중..."
        apt-get update
        apt-get install -y htop btop
        echo "[완료] htop 및 btop 설치가 완료되었습니다."
        ;;

    install-macro-tools)
        echo "[정보] 매크로 실행 도구(xdotool, xclip) 설치 중..."
        apt-get update
        apt-get install -y xdotool xclip
        echo "[완료] xdotool 및 xclip 설치가 완료되었습니다."
        ;;

    install-apt-font)
        FONT_PKG="${1:-}"
        case "$FONT_PKG" in
            fonts-nanum|fonts-nanum-coding|fonts-noto-cjk|fonts-jetbrains-mono|fonts-firacode)
                echo "[정보] 폰트 패키지 설치 중: ${FONT_PKG}"
                apt-get update
                apt-get install -y "$FONT_PKG"
                fc-cache -f
                echo "[완료] ${FONT_PKG} 설치 및 폰트 캐시 갱신이 완료되었습니다."
                ;;
            *)
                echo "[오류] 허용되지 않은 폰트 패키지입니다: ${FONT_PKG}" >&2
                exit 1
                ;;
        esac
        ;;

    remove-apt-font)
        FONT_PKG="${1:-}"
        case "$FONT_PKG" in
            fonts-nanum|fonts-nanum-coding|fonts-noto-cjk|fonts-jetbrains-mono|fonts-firacode)
                echo "[정보] 폰트 패키지 제거 중: ${FONT_PKG}"
                apt-get remove -y "$FONT_PKG"
                fc-cache -f
                echo "[완료] ${FONT_PKG} 제거가 완료되었습니다."
                ;;
            *)
                echo "[오류] 허용되지 않은 폰트 패키지입니다: ${FONT_PKG}" >&2
                exit 1
                ;;
        esac
        ;;

    remove-apt-package|purge-apt-package)
        TARGET_PKG="${1:-}"
        if [[ ! "$TARGET_PKG" =~ ^[a-z0-9][a-z0-9+.-]+$ ]]; then
            echo "[오류] 올바르지 않은 패키지 이름입니다: ${TARGET_PKG}" >&2
            exit 1
        fi
        case "$TARGET_PKG" in
            cinnamon*|nemo*|muffin*|mint*|ubuntu*|linux-*|systemd*|xorg*|xserver*|lightdm*|apt*|dpkg*|bash|sudo|coreutils|libc6|dbus*|polkit*|policykit*|python3*|network-manager*|gnome-keyring*|gnome-terminal*|pulseaudio*|pipewire*|xapp*|xdg-*)
                echo "[오류] 핵심 시스템 패키지는 안전을 위해 삭제할 수 없습니다: ${TARGET_PKG}" >&2
                exit 1
                ;;
        esac
        if [[ "$ACTION" == "purge-apt-package" ]]; then
            echo "[정보] APT 패키지 및 설정 완전 삭제(purge) 중: ${TARGET_PKG}"
            apt-get purge -y "$TARGET_PKG"
        else
            echo "[정보] APT 패키지 삭제 중: ${TARGET_PKG}"
            apt-get remove -y "$TARGET_PKG"
        fi
        echo "[완료] ${TARGET_PKG} 삭제가 완료되었습니다."
        ;;

    autoremove-apt)
        echo "[정보] 미사용 APT 의존성 패키지 정리 중..."
        apt-get autoremove -y
        echo "[완료] 미사용 패키지 정리가 완료되었습니다."
        ;;

    drop-caches)
        echo "[정보] 디스크 버퍼 동기화(sync) 및 페이지 캐시 정리 중..."
        sync
        echo 3 > /proc/sys/vm/drop_caches
        echo "[완료] Linux 페이지·dentry·inode 캐시 정리가 완료되었습니다."
        ;;

    flush-swap)
        echo "[정보] 스왑 회수 전 여유 메모리 안전 점검 중..."
        MEM_AVAIL_KB="$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)"
        SWAP_TOTAL_KB="$(awk '/^SwapTotal:/ {print $2}' /proc/meminfo)"
        SWAP_FREE_KB="$(awk '/^SwapFree:/ {print $2}' /proc/meminfo)"
        SWAP_USED_KB=$((SWAP_TOTAL_KB - SWAP_FREE_KB))
        SAFE_NEED_KB=$((SWAP_USED_KB + 524288))
        if [[ "$SWAP_USED_KB" -le 0 ]]; then
            echo "[안내] 현재 사용 중인 스왑 메모리가 없습니다."
            exit 0
        fi
        if [[ "$MEM_AVAIL_KB" -lt "$SAFE_NEED_KB" ]]; then
            echo "[오류] 여유 RAM(${MEM_AVAIL_KB} KB)이 부족해 스왑(${SWAP_USED_KB} KB)을 안전하게 회수할 수 없습니다." >&2
            exit 1
        fi
        echo "[정보] 스왑 메모리 회수 중 (swapoff -a && swapon -a)..."
        swapoff -a
        swapon -a
        echo "[완료] 스왑 메모리를 RAM으로 안전하게 회수했습니다."
        ;;

    apply-sysctl-memory)
        SWAPPINESS="${1:-10}"
        VFS_PRESSURE="${2:-50}"
        if [[ ! "$SWAPPINESS" =~ ^[0-9]+$ ]] || (( SWAPPINESS < 0 || SWAPPINESS > 100 )); then
            echo "[오류] swappiness 값은 0~100 범위여야 합니다: ${SWAPPINESS}" >&2
            exit 1
        fi
        if [[ ! "$VFS_PRESSURE" =~ ^[0-9]+$ ]] || (( VFS_PRESSURE < 10 || VFS_PRESSURE > 200 )); then
            echo "[오류] vfs_cache_pressure 값은 10~200 범위여야 합니다: ${VFS_PRESSURE}" >&2
            exit 1
        fi
        cat <<EOF > /etc/sysctl.d/99-cinammon-addon-memory.conf
# Managed by cinammon-addon (Memory Optimization)
vm.swappiness=${SWAPPINESS}
vm.vfs_cache_pressure=${VFS_PRESSURE}
EOF
        sysctl -w "vm.swappiness=${SWAPPINESS}" "vm.vfs_cache_pressure=${VFS_PRESSURE}"
        echo "[완료] 커널 메모리 파라미터 적용 완료 (swappiness=${SWAPPINESS}, vfs_cache_pressure=${VFS_PRESSURE})."
        ;;

    reset-sysctl-memory)
        rm -f /etc/sysctl.d/99-cinammon-addon-memory.conf
        sysctl -w vm.swappiness=60 vm.vfs_cache_pressure=100
        echo "[완료] 커널 메모리 파라미터를 기본값(60 / 100)으로 복원했습니다."
        ;;

    enable-zram)
        ZRAM_PCT="${1:-50}"
        if [[ ! "$ZRAM_PCT" =~ ^[0-9]+$ ]] || (( ZRAM_PCT < 10 || ZRAM_PCT > 100 )); then
            echo "[오류] ZRAM 비율은 10~100% 범위여야 합니다: ${ZRAM_PCT}" >&2
            exit 1
        fi
        if ! dpkg-query -W -f='${Status}' zram-tools 2>/dev/null | grep -q "install ok installed"; then
            echo "[정보] zram-tools 패키지 설치 중..."
            apt-get update
            apt-get install -y zram-tools
        fi
        cat <<EOF > /etc/default/zramswap
# Managed by cinammon-addon (Memory Optimization)
ALGO=zstd
PERCENT=${ZRAM_PCT}
PRIORITY=100
EOF
        systemctl enable zramswap.service
        systemctl restart zramswap.service
        echo "[완료] ZRAM 압축 스왑(zstd, ${ZRAM_PCT}%)을 활성화했습니다."
        ;;

    disable-zram)
        if systemctl list-unit-files | grep -q "^zramswap\.service"; then
            systemctl disable --now zramswap.service || true
            echo "[완료] ZRAM 압축 스왑(zramswap.service)을 비활성화했습니다."
        else
            echo "[안내] 활성화된 zramswap.service가 없습니다."
        fi
        ;;

    install-crd)
        TARGET_USER="${1:-}"
        LOCAL_DEB="${2:-}"
        if [[ ! "$TARGET_USER" =~ ^[a-z_][a-z0-9_-]*$ ]]; then
            echo "[오류] 올바르지 않은 사용자 이름입니다: ${TARGET_USER}" >&2
            exit 1
        fi
        WORK_DIR="$(mktemp -d /tmp/cinammon-crd-XXXXXX)"
        TMP_FILES+=("$WORK_DIR")
        ORIG_DEB="${WORK_DIR}/crd_orig.deb"
        REPACK_DIR="${WORK_DIR}/repack"
        OUT_DEB="${WORK_DIR}/crd_mint.deb"

        if [[ -n "$LOCAL_DEB" && -f "$LOCAL_DEB" && "${LOCAL_DEB##*.}" == "deb" ]]; then
            echo "[정보] 로컬 .deb 사용: ${LOCAL_DEB}"
            cp "$LOCAL_DEB" "$ORIG_DEB"
        else
            echo "[정보] Chrome Remote Desktop 공식 .deb 다운로드 중..."
            curl -fL --retry 3 --connect-timeout 15 -o "$ORIG_DEB" \
                "https://dl.google.com/linux/direct/chrome-remote-desktop_current_amd64.deb"
        fi

        echo "[정보] Linux Mint 22.x 호환성 확인 및 리패키징 중..."
        mkdir -p "$REPACK_DIR"
        dpkg-deb -R "$ORIG_DEB" "$REPACK_DIR"
        if grep -q 'libxtst6 (>= 2:1\.2\.5)' "${REPACK_DIR}/DEBIAN/control"; then
            sed -i 's/libxtst6 (>= 2:1\.2\.5)/libxtst6 (>= 2:1.2.3)/g' "${REPACK_DIR}/DEBIAN/control"
            echo "[정보] libxtst6 의존성 조건을 2:1.2.3으로 조정했습니다."
        fi
        dpkg-deb -b "$REPACK_DIR" "$OUT_DEB"

        echo "[정보] 패키지 설치 중..."
        apt-get update
        apt-get install -y "$OUT_DEB"
        apt-mark hold chrome-remote-desktop
        if getent group chrome-remote-desktop >/dev/null 2>&1; then
            usermod -aG chrome-remote-desktop "$TARGET_USER"
        fi
        if [[ -f /etc/X11/Xwrapper.config ]]; then
            sed -i 's/^allowed_users=.*/allowed_users=anybody/' /etc/X11/Xwrapper.config
        fi
        rm -rf "$WORK_DIR"
        echo "[완료] Chrome Remote Desktop 설치 및 Mint 호환 설정이 완료되었습니다."
        ;;

    remove-crd)
        TARGET_USER="${1:-}"
        if [[ ! "$TARGET_USER" =~ ^[a-z_][a-z0-9_-]*$ ]]; then
            echo "[오류] 올바르지 않은 사용자 이름입니다: ${TARGET_USER}" >&2
            exit 1
        fi
        systemctl disable --now "chrome-remote-desktop@${TARGET_USER}.service" 2>/dev/null || true
        apt-mark unhold chrome-remote-desktop 2>/dev/null || true
        apt-get purge -y chrome-remote-desktop
        echo "[완료] Chrome Remote Desktop 제거가 완료되었습니다."
        ;;

    patch-crd-display0)
        TARGET_USER="${1:-}"
        if [[ ! "$TARGET_USER" =~ ^[a-z_][a-z0-9_-]*$ ]]; then
            echo "[오류] 올바르지 않은 사용자 이름입니다: ${TARGET_USER}" >&2
            exit 1
        fi
        SHARED_LIB="/opt/google/chrome-remote-desktop/shared_lib.py"
        if [[ ! -f "$SHARED_LIB" ]]; then
            echo "[오류] shared_lib.py를 찾을 수 없습니다. 먼저 Chrome Remote Desktop을 설치해 주세요." >&2
            exit 1
        fi
        if [[ ! -f "${SHARED_LIB}.orig" ]]; then
            cp "$SHARED_LIB" "${SHARED_LIB}.orig"
            echo "[정보] 원본 백업 생성: ${SHARED_LIB}.orig"
        fi
        python3 - "$SHARED_LIB" <<'PYEOF'
import sys
from pathlib import Path

p = Path(sys.argv[1])
text = p.read_text(encoding="utf-8")
marker = 'Attaching Chrome Remote Desktop directly to existing display :0.'
if marker in text:
    print("[안내] 이미 현재 화면(:0) 실시간 공유 패치가 적용되어 있습니다.")
    sys.exit(0)

old = (
    '  def launch_session(self, *args, **kwargs):\n'
    '    logging.info("Launching X server and X session.")\n'
    '    super(XDesktop, self).launch_session(*args, **kwargs)'
)
new = (
    '  def launch_session(self, server_args, backoff_time):\n'
    '    if os.path.exists(X_SOCKET_FILE_TEMPLATE % 0):\n'
    '      logging.info("Attaching Chrome Remote Desktop directly to existing display :0.")\n'
    '      self._setup_gnubby()\n'
    '      self.child_env["DISPLAY"] = ":0"\n'
    '      self.child_env["XAUTHORITY"] = os.path.expanduser("~/.Xauthority")\n'
    '      self._wait_for_x()\n'
    '      self.server_proc = subprocess.Popen(["sleep", "infinity"], env=self.child_env)\n'
    '      self.session_proc = None\n'
    '      self.server_inhibitor.record_started(MINIMUM_PROCESS_LIFETIME, backoff_time)\n'
    '      return\n'
    '    logging.info("Launching X server and X session.")\n'
    '    super(XDesktop, self).launch_session(server_args, backoff_time)'
)
if old not in text:
    print("[오류] shared_lib.py에서 패치 대상 함수를 찾지 못했습니다.", file=sys.stderr)
    sys.exit(1)
p.write_text(text.replace(old, new, 1), encoding="utf-8")
print("[완료] 현재 화면(:0) 실시간 공유 패치를 적용했습니다.")
PYEOF
        if [[ -f /etc/X11/Xwrapper.config ]]; then
            sed -i 's/^allowed_users=.*/allowed_users=anybody/' /etc/X11/Xwrapper.config
        fi
        # Ensure CRD retries automatically after boot until user logs into LightDM (:0 .Xauthority becomes valid)
        # and restores X11 key auto-repeat (xset r on) after attaching to :0.
        mkdir -p /etc/systemd/system/chrome-remote-desktop@.service.d
        cat <<'EOF' > /etc/systemd/system/chrome-remote-desktop@.service.d/display0-restart.conf
[Unit]
StartLimitIntervalSec=0

[Service]
Restart=on-failure
RestartSec=10
ExecStartPost=-/bin/sh -c 'sleep 4 && DISPLAY=:0 XAUTHORITY=/home/%i/.Xauthority xset r on'
EOF
        systemctl daemon-reload
        echo "[완료] 부팅 후 로그인 대기 자동 재시도 설정(display0-restart.conf)을 적용했습니다."
        if systemctl is-active --quiet "chrome-remote-desktop@${TARGET_USER}.service" \
            || systemctl is-enabled --quiet "chrome-remote-desktop@${TARGET_USER}.service"; then
            systemctl restart "chrome-remote-desktop@${TARGET_USER}.service"
            echo "[완료] chrome-remote-desktop@${TARGET_USER}.service를 재시작했습니다."
        fi
        ;;

    restore-crd-virtual)
        TARGET_USER="${1:-}"
        if [[ ! "$TARGET_USER" =~ ^[a-z_][a-z0-9_-]*$ ]]; then
            echo "[오류] 올바르지 않은 사용자 이름입니다: ${TARGET_USER}" >&2
            exit 1
        fi
        SHARED_LIB="/opt/google/chrome-remote-desktop/shared_lib.py"
        if [[ ! -f "${SHARED_LIB}.orig" ]]; then
            echo "[안내] 복원할 원본 백업(${SHARED_LIB}.orig)이 없습니다."
            exit 0
        fi
        cp "${SHARED_LIB}.orig" "$SHARED_LIB"
        rm -f /etc/systemd/system/chrome-remote-desktop@.service.d/display0-restart.conf
        systemctl daemon-reload
        echo "[완료] 원본 가상 세션(:20) 모드로 복원했습니다."
        if systemctl is-active --quiet "chrome-remote-desktop@${TARGET_USER}.service" \
            || systemctl is-enabled --quiet "chrome-remote-desktop@${TARGET_USER}.service"; then
            systemctl restart "chrome-remote-desktop@${TARGET_USER}.service"
            echo "[완료] chrome-remote-desktop@${TARGET_USER}.service를 재시작했습니다."
        fi
        ;;

    crd-service)
        SUB_ACT="${1:-}"
        TARGET_USER="${2:-}"
        if [[ ! "$TARGET_USER" =~ ^[a-z_][a-z0-9_-]*$ ]]; then
            echo "[오류] 올바르지 않은 사용자 이름입니다: ${TARGET_USER}" >&2
            exit 1
        fi
        SVC="chrome-remote-desktop@${TARGET_USER}.service"
        case "$SUB_ACT" in
            start|restart|stop|enable|disable)
                systemctl "$SUB_ACT" "$SVC"
                echo "[완료] ${SVC} -> ${SUB_ACT} 완료"
                ;;
            enable-now)
                systemctl enable --now "$SVC"
                echo "[완료] ${SVC} 부팅 자동 실행 활성화 및 시작 완료"
                ;;
            *)
                echo "[오류] 지원하지 않는 서비스 동작입니다: ${SUB_ACT}" >&2
                exit 1
                ;;
        esac
        ;;

    set-lightdm-autologin)
        MODE="${1:-}"
        TARGET_USER="${2:-}"
        if [[ "$MODE" != "enable" && "$MODE" != "disable" ]]; then
            echo "[오류] 지원하지 않는 모드입니다 (enable|disable): ${MODE}" >&2
            exit 1
        fi
        if [[ ! "$TARGET_USER" =~ ^[a-z_][a-z0-9_-]*$ ]] || ! id -u "$TARGET_USER" >/dev/null 2>&1; then
            echo "[오류] 올바르지 않은 사용자 이름입니다: ${TARGET_USER}" >&2
            exit 1
        fi
        CONF_DIR="/etc/lightdm/lightdm.conf.d"
        CONF_FILE="${CONF_DIR}/80-cinammon-addon-autologin.conf"
        if [[ "$MODE" == "enable" ]]; then
            mkdir -p "$CONF_DIR"
            cat <<EOF > "$CONF_FILE"
[Seat:*]
autologin-user=${TARGET_USER}
autologin-user-timeout=0
EOF
            chmod 644 "$CONF_FILE"
            echo "[완료] LightDM 자동 로그인 활성화 (${TARGET_USER}): ${CONF_FILE}"
        else
            rm -f "$CONF_FILE"
            echo "[완료] LightDM 자동 로그인 설정 파일 제거: ${CONF_FILE}"
        fi
        ;;

    *)
        echo "[오류] 지원하지 않는 작업입니다: ${ACTION}" >&2
        exit 2
        ;;
esac
