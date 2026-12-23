#!/bin/sh
# Hold Chrome Remote Desktop back at boot until the local desktop (:0) can be shared.
# Started too early, it finds no :0 and opens its own virtual screen (:20) instead.
# Always succeeds within the given limits, so a PC without a screen still boots and
# falls back to the virtual screen.
# Usage: wait-for-display.sh [socket_seconds] [login_seconds] [display_number]
socket_left="${1:-60}"
login_left="${2:-20}"
number="${3:-0}"

DISPLAY=":${number}"
XAUTHORITY="$(getent passwd "$(id -u)" | cut -d: -f6)/.Xauthority"
export DISPLAY XAUTHORITY

# 1) The X server has to exist.
while [ ! -S "/tmp/.X11-unix/X${number}" ]; do
    [ "$socket_left" -gt 0 ] || exit 0
    socket_left=$((socket_left - 1))
    sleep 1
done

# 2) The user has to be logged in on it. With a manual login this can take any amount
#    of time, so give up here and let Restart=on-failure keep retrying.
while ! timeout 2 xset q >/dev/null 2>&1; do
    [ "$login_left" -gt 0 ] || exit 0
    login_left=$((login_left - 1))
    sleep 1
done
exit 0
