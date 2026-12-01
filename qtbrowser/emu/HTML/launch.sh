#!/bin/sh
# Emu/HTML 启动脚本：用浏览器打开选中的 html
# $1 = /mnt/SDCARD/Roms/HTML/xxx.html
f="$1"
if [ -z "$f" ] || [ ! -f "$f" ]; then
    f="/mnt/SDCARD/Roms/HTML/index.html"
fi
exec sh /mnt/SDCARD/App/QtBrowser/launch.sh "file://$f"
