#!/usr/bin/env bash
# Uninstall cs_cinammon_addon from Cinnamon System Settings.
set -euo pipefail

MODULE_LINK="/usr/share/cinnamon/cinnamon-settings/modules/cs_cinammon_addon.py"
INSTALL_DIR="/usr/share/cinammon-addon"

if [[ "${EUID}" -ne 0 ]]; then
    echo "[오류] 제거하려면 sudo 권한이 필요합니다."
    echo "실행 예: sudo $0"
    exit 1
fi

if [[ -L "${MODULE_LINK}" || -f "${MODULE_LINK}" ]]; then
    rm -f "${MODULE_LINK}"
    echo "[완료] 모듈 링크 제거: ${MODULE_LINK}"
else
    echo "[안내] 등록된 모듈 링크가 없습니다."
fi

if [[ -d "${INSTALL_DIR}" ]]; then
    rm -rf "${INSTALL_DIR}"
    echo "[완료] 설치 디렉터리 제거: ${INSTALL_DIR}"
fi

rm -f /usr/share/icons/hicolor/scalable/apps/cinammon-addon.svg /usr/share/pixmaps/cinammon-addon.svg
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi
