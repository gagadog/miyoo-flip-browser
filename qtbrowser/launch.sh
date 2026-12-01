#!/bin/sh
# launch.sh [url]
#   无参数        -> 打开前置 UI（launcher.py）
#   带 url/文件   -> 直接用浏览器打开（Emu 里的 HTML 分类走这条）
#
# 统一流程：setsid 脱离 -> 停掉原版 UI -> 跑 -> 退出后拉起唯一 runmiyoo
trap '' HUP

DIR=$(cd "$(dirname "$0")" && pwd)
LOG="$DIR/browser.log"
log() { echo "[$(date +%H:%M:%S)] $*" >> "$LOG"; }

if [ -z "$MIYOO_BROWSER_DETACHED" ]; then
    export MIYOO_BROWSER_DETACHED=1
    exec setsid "$0" "$@"
fi

export PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
[ "$BROWSER_ALLOW_SHOT" = "1" ] || unset BROWSER_SHOT

URL="$1"
log "===== 启动 (cwd=$PWD url=${URL:-launcher}) ====="

if pgrep -f 'QtBrowser/(app|launcher).py' >/dev/null 2>&1; then
    log "已有实例，忽略"
    exit 0
fi

/etc/init.d/S60mainui stop >/dev/null 2>&1
i=0
while [ $i -lt 30 ]; do
    for p in $(pgrep -f runmiyoo 2>/dev/null); do kill -9 "$p" 2>/dev/null; done
    killall -9 MainUI >/dev/null 2>&1
    if ! pgrep -f runmiyoo >/dev/null 2>&1 && ! pgrep MainUI >/dev/null 2>&1; then
        break
    fi
    sleep 0.2
    i=$((i+1))
done
sleep 1
log "UI 已停"

# 性能（不改亮度）
for c in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    echo performance > "$c" 2>/dev/null
done

if [ -n "$URL" ]; then
    # 直接进浏览器
    killall miyoo-inputd >/dev/null 2>&1
    "$DIR/bin/miyoo-inputd" -v >> "$LOG" 2>&1 &
    T0=$(date +%s)
    BROWSER_HOME="$URL" "$DIR/pyqt-launch.sh" >> "$LOG" 2>&1
    rc=$?
    killall miyoo-inputd >/dev/null 2>&1
    log "浏览器退出 rc=$rc 运行 $(( $(date +%s) - T0 )) 秒"
else
    # 前置 UI
    T0=$(date +%s)
    "$DIR/pyqt-launch.sh" "$DIR/launcher.py" >> "$LOG" 2>&1
    rc=$?
    log "Launcher 退出 rc=$rc 运行 $(( $(date +%s) - T0 )) 秒"
fi

sleep 1
log "恢复 UI"
for p in $(pgrep -f runmiyoo 2>/dev/null); do kill -9 "$p" 2>/dev/null; done
killall -9 MainUI >/dev/null 2>&1
sleep 1
env -u BROWSER_SHOT -u BROWSER_HOME -u BROWSER_UI_MODE -u MIYOO_BROWSER_DETACHED \
    HOME=/root setsid /usr/miyoo/bin/runmiyoo.sh >/dev/null 2>&1 </dev/null &

exit $rc
