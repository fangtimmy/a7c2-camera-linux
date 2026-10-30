#!/bin/sh
set -u
export HOME=/root
export DISPLAY=:0
export XDG_RUNTIME_DIR=/run/user/0

mkdir -p /run/user/0 /run/dbus /tmp/.X11-unix /var/log
chmod 700 /run/user/0
chmod 1777 /tmp/.X11-unix

pkill -f 'Xvfb :0' 2>/dev/null || true
pkill -f 'xfce4-session' 2>/dev/null || true
pkill -f 'x11vnc' 2>/dev/null || true
sleep 1

Xvfb :0 -screen 0 1280x720x24 -nolisten tcp >/var/log/xvfb.log 2>&1 &
sleep 1

dbus-daemon --system --fork >/var/log/dbus.log 2>&1 || true
dbus-launch --exit-with-session startxfce4 >/var/log/xfce.log 2>&1 &
sleep 4

x11vnc -display :0 -forever -shared -noxdamage -rfbauth /etc/x11vnc.pass \
       -rfbport 5900 -bg -o /var/log/x11vnc.log
ip -4 addr >/var/log/a7c2-net.txt 2>&1 || true
echo "started" >/var/log/a7c2-started.txt
