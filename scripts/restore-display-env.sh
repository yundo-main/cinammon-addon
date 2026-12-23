#!/bin/sh
# Point `systemd --user` and D-Bus activation back at the local desktop (:0).
# Chrome Remote Desktop unsets DISPLAY/XAUTHORITY there when it stops (or leaves its
# virtual :20 behind), after which gnome-terminal can no longer open a window on :0.
# Runs as the desktop user, never as root.
# Usage: restore-display-env.sh [delay_seconds]
sleep "${1:-0}"

XDG_RUNTIME_DIR="/run/user/$(id -u)"
DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR}/bus"
DISPLAY=":0"
XAUTHORITY="$(getent passwd "$(id -u)" | cut -d: -f6)/.Xauthority"
export XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS DISPLAY XAUTHORITY

# Before login (or when :0 belongs to someone else) there is nothing to restore.
xset q >/dev/null 2>&1 || exit 0

# CRD can also turn off X11 key auto-repeat when it attaches to :0.
xset r on
dbus-update-activation-environment --systemd DISPLAY XAUTHORITY
