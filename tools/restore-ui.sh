#!/bin/sh
killall -9 python3 2>/dev/null
killall -9 miyoo-inputd 2>/dev/null
for p in $(pgrep -f runmiyoo); do kill -9 "$p" 2>/dev/null; done
killall -9 MainUI 2>/dev/null
sleep 2
env -u BROWSER_SHOT -u BROWSER_HOME -u BROWSER_UI_MODE HOME=/root \
    setsid /usr/miyoo/bin/runmiyoo.sh >/dev/null 2>&1 </dev/null &
sleep 6
ps | grep -E 'MainUI|runmiyoo' | grep -v grep
