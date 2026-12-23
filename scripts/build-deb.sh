#!/usr/bin/env bash
# Build an installable Debian (.deb) package for cinammon-addon.
# Usage:
#   ./scripts/build-deb.sh
# Output:
#   dist/cinammon-addon_<version>_all.deb
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PKG_NAME="cinammon-addon"
VERSION="$(python3 -c "import sys; sys.path.insert(0, '${PROJECT_ROOT}'); import cinammon_addon; print(cinammon_addon.__version__)")"
ARCH="all"
DIST_DIR="${PROJECT_ROOT}/dist"
OUT_DEB="${DIST_DIR}/${PKG_NAME}_${VERSION}_${ARCH}.deb"

STAGE_DIR="$(mktemp -d /tmp/cinammon-addon-deb-XXXXXX)"
cleanup() {
    rm -rf "${STAGE_DIR}"
}
trap cleanup EXIT

APP_DIR="${STAGE_DIR}/usr/share/${PKG_NAME}"
CS_MOD_DIR="${STAGE_DIR}/usr/share/cinnamon/cinnamon-settings/modules"
DESKTOP_DIR="${STAGE_DIR}/usr/share/applications"
ICON_HICOLOR_DIR="${STAGE_DIR}/usr/share/icons/hicolor/scalable/apps"
PIXMAPS_DIR="${STAGE_DIR}/usr/share/pixmaps"

mkdir -p \
    "${STAGE_DIR}/DEBIAN" \
    "${APP_DIR}" \
    "${CS_MOD_DIR}" \
    "${DESKTOP_DIR}" \
    "${ICON_HICOLOR_DIR}" \
    "${PIXMAPS_DIR}" \
    "${DIST_DIR}"

chmod 755 "${STAGE_DIR}" "${STAGE_DIR}/DEBIAN"

# Copy project payload (excluding caches and test/build artifacts)
cp -a "${PROJECT_ROOT}/cs_cinammon_addon.py" "${APP_DIR}/"
cp -a "${PROJECT_ROOT}/README.md" "${APP_DIR}/"
cp -a "${PROJECT_ROOT}/cinammon_addon" "${APP_DIR}/"
cp -a "${PROJECT_ROOT}/scripts" "${APP_DIR}/"
cp -a "${PROJECT_ROOT}/docs" "${APP_DIR}/"
# The published APT repository holds an older .deb, so keep it out of the package
rm -rf "${APP_DIR}/docs/apt"
cp -a "${PROJECT_ROOT}/assets" "${APP_DIR}/"

# Install scalable app icon into standard Freedesktop icon paths
cp -a "${PROJECT_ROOT}/assets/cinammon-addon.svg" "${ICON_HICOLOR_DIR}/cinammon-addon.svg"
cp -a "${PROJECT_ROOT}/assets/cinammon-addon.svg" "${PIXMAPS_DIR}/cinammon-addon.svg"
chmod 644 "${ICON_HICOLOR_DIR}/cinammon-addon.svg" "${PIXMAPS_DIR}/cinammon-addon.svg"

# Remove any __pycache__ / *.pyc / build-deb.sh from packaged runtime payload
find "${APP_DIR}" -type d -name "__pycache__" -exec rm -rf {} +
find "${APP_DIR}" -type f -name "*.py[co]" -delete
rm -f "${APP_DIR}/scripts/build-deb.sh"

chmod 755 \
    "${APP_DIR}/cs_cinammon_addon.py" \
    "${APP_DIR}/scripts/privileged-helper.sh" \
    "${APP_DIR}/scripts/run-macro.py" \
    "${APP_DIR}/scripts/restore-display-env.sh" \
    "${APP_DIR}/scripts/wait-for-display.sh" \
    "${APP_DIR}/scripts/system-overlay.py"

# Symlink Cinnamon System Settings module entry point
ln -s "/usr/share/${PKG_NAME}/cs_cinammon_addon.py" "${CS_MOD_DIR}/cs_cinammon_addon.py"

# App menu shortcut for quick standalone launch
cat <<'EOF' > "${DESKTOP_DIR}/cinammon-addon.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=시나몬 애드온
Name[en]=Cinnamon Addon
Comment=한영키, 단축키, 매크로, 브라우저, Google Drive, 원격 데스크톱, 메모리, 오버레이, 폰트, 바탕화면, 프로그램 삭제
Exec=cinnamon-settings cinammon_addon
Icon=cinammon-addon
Terminal=false
Categories=Settings;System;
StartupNotify=true
EOF
chmod 644 "${DESKTOP_DIR}/cinammon-addon.desktop"

INSTALLED_SIZE_KB="$(du -sk "${STAGE_DIR}/usr" | awk '{print $1}')"

cat <<EOF > "${STAGE_DIR}/DEBIAN/control"
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Installed-Size: ${INSTALLED_SIZE_KB}
Depends: python3 (>= 3.10), python3-gi, python3-xapp, python3-cairo, cinnamon, pkexec | policykit-1, curl
Recommends: xdotool, xclip, rclone, fuse3, flatpak
Maintainer: yundo-main <yundo-main@users.noreply.github.com>
Description: Cinnamon Addon for Linux Mint System Settings
 A unified Cinnamon System Settings module providing 11 Korean user and
 developer utilities: Hangul toggle optimization, Windows-style shortcuts,
 macro editor, Chrome/Whale installer,
 Google Drive mount, Chrome Remote Desktop (:0 live sharing & auto-login),
 task manager, memory optimizer, desktop CPU/RAM/Battery overlay, font
 manager, and safe program uninstaller.
EOF

cat <<'EOF' > "${STAGE_DIR}/DEBIAN/postinst"
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi
# Keep the drop-in written by "현재 화면(:0) 공유 적용" in step with this version.
CONF=/etc/systemd/system/chrome-remote-desktop@.service.d/display0-restart.conf
NEW=/usr/share/cinammon-addon/scripts/crd-display0.conf
if [ "$1" = configure ] && [ -f "$CONF" ] && ! cmp -s "$NEW" "$CONF"; then
    cp "$NEW" "$CONF"
    systemctl daemon-reload || true
fi
exit 0
EOF
chmod 755 "${STAGE_DIR}/DEBIAN/postinst"

cat <<'EOF' > "${STAGE_DIR}/DEBIAN/postrm"
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi
exit 0
EOF
chmod 755 "${STAGE_DIR}/DEBIAN/postrm"

# Normalize all packaged directory permissions to Debian standard 0755
find "${STAGE_DIR}" -type d -exec chmod 755 {} +

# Build with clean root ownership inside the archive
dpkg-deb --root-owner-group --build "${STAGE_DIR}" "${OUT_DEB}"
echo ""
echo "[완료] Debian 패키지 생성 완료:"
echo "  ${OUT_DEB}"
echo ""
echo "설치 방법:"
echo "  sudo apt install -y ${OUT_DEB}"
