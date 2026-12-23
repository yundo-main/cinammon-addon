#!/usr/bin/env bash
# Install cs_cinammon_addon into Cinnamon System Settings.
# Usage:
#   sudo ./install.sh         # Install to /usr/share/cinammon-addon and register module
#   sudo ./install.sh --dev   # Symlink directly to this workspace for live development
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CS_MODULES_DIR="/usr/share/cinnamon/cinnamon-settings/modules"
MODULE_LINK="${CS_MODULES_DIR}/cs_cinammon_addon.py"
INSTALL_DIR="/usr/share/cinammon-addon"

if [[ "${EUID}" -ne 0 ]]; then
    echo "[오류] 시스템 경로(${CS_MODULES_DIR})에 등록하려면 sudo 권한이 필요합니다."
    echo "실행 예: sudo $0 ${1:-}"
    exit 1
fi

if [[ ! -d "${CS_MODULES_DIR}" ]]; then
    echo "[오류] Cinnamon 환경설정 모듈 경로를 찾을 수 없습니다: ${CS_MODULES_DIR}"
    exit 1
fi

chmod +x "${SCRIPT_DIR}/cs_cinammon_addon.py"
chmod +x "${SCRIPT_DIR}/scripts/privileged-helper.sh"
chmod +x "${SCRIPT_DIR}/scripts/run-macro.py"
chmod +x "${SCRIPT_DIR}/scripts/restore-display-env.sh"
chmod +x "${SCRIPT_DIR}/scripts/wait-for-display.sh"
chmod +x "${SCRIPT_DIR}/scripts/system-overlay.py"

if [[ "${1:-}" == "--dev" ]]; then
    ln -sfn "${SCRIPT_DIR}/cs_cinammon_addon.py" "${MODULE_LINK}"
    echo "[완료] 개발용 심볼릭 링크를 등록했습니다:"
    echo "  ${MODULE_LINK} -> ${SCRIPT_DIR}/cs_cinammon_addon.py"
else
    rm -rf "${INSTALL_DIR}"
    mkdir -p "${INSTALL_DIR}"
    cp -a "${SCRIPT_DIR}/cs_cinammon_addon.py" "${INSTALL_DIR}/"
    cp -a "${SCRIPT_DIR}/cinammon_addon" "${INSTALL_DIR}/"
    cp -a "${SCRIPT_DIR}/scripts" "${INSTALL_DIR}/"
    cp -a "${SCRIPT_DIR}/docs" "${INSTALL_DIR}/"
    cp -a "${SCRIPT_DIR}/assets" "${INSTALL_DIR}/"
    chmod +x "${INSTALL_DIR}/cs_cinammon_addon.py"
    chmod +x "${INSTALL_DIR}/scripts/privileged-helper.sh"
    chmod +x "${INSTALL_DIR}/scripts/run-macro.py"
    chmod +x "${INSTALL_DIR}/scripts/restore-display-env.sh"
    chmod +x "${INSTALL_DIR}/scripts/wait-for-display.sh"
    chmod +x "${INSTALL_DIR}/scripts/system-overlay.py"
    ln -sfn "${INSTALL_DIR}/cs_cinammon_addon.py" "${MODULE_LINK}"
    echo "[완료] 시스템 설치가 완료되었습니다:"
    echo "  설치 경로: ${INSTALL_DIR}"
    echo "  모듈 링크: ${MODULE_LINK}"
fi

# Install scalable custom app icon
install -Dm644 "${SCRIPT_DIR}/assets/cinammon-addon.svg" /usr/share/icons/hicolor/scalable/apps/cinammon-addon.svg
install -Dm644 "${SCRIPT_DIR}/assets/cinammon-addon.svg" /usr/share/pixmaps/cinammon-addon.svg
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi

echo ""
echo "테스트 실행:"
echo "  cinnamon-settings cinammon_addon"
