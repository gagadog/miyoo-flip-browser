#!/bin/sh
# pyqt-launch.sh —— 运行 PyQt 程序（默认 app.py，可传脚本名）
DIR=$(cd "$(dirname "$0")" && pwd)
PY="$DIR/runtime/pyqt5"
RT="$DIR/runtime"

export HOME="$DIR/home"
mkdir -p "$HOME"

export LD_LIBRARY_PATH="$PY/lib:$RT/lib:/usr/lib"
export PYTHONHOME="$PY/python"
export PYTHONPATH="$PY/python/lib/python3.9/site-packages:$PY/python/lib/python3.9"
export PYTHONDONTWRITEBYTECODE=1

export QT_PLUGIN_PATH="$PY/lib/qt5/plugins"
export QT_QPA_PLATFORM_PLUGIN_PATH="$PY/lib/qt5/plugins/platforms"
: "${QT_QPA_PLATFORM:=linuxfb:fb=/dev/fb0}"
: "${QT_QUICK_BACKEND:=software}"
export QT_QPA_PLATFORM QT_QUICK_BACKEND

export QTWEBENGINEPROCESS_PATH="$PY/lib/qt5/libexec/QtWebEngineProcess"
export QTWEBENGINE_RESOURCES_PATH="$PY/share/qt5/resources"
export QTWEBENGINE_LOCALES_PATH="$PY/share/qt5/translations/qtwebengine_locales"
export QTWEBENGINE_DISABLE_SANDBOX=1
export QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu --no-sandbox --disable-features=UseChromeOSDirectVideoDecoder"

export XKB_CONFIG_ROOT="$RT/share/X11/xkb"
export XDG_RUNTIME_DIR=/tmp/xdg-pyqt
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

FCF="$PY/share/fonts/fonts.conf"
mkdir -p "$PY/share/fonts"
cat > "$FCF" <<EOF
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>$PY/share/fonts</dir>
  <cachedir>/tmp/fc-cache-qtb</cachedir>
  <match target="pattern">
    <test qual="any" name="family"><string>sans-serif</string></test>
    <edit name="family" mode="assign" binding="strong"><string>WenQuanYi Micro Hei</string></edit>
  </match>
</fontconfig>
EOF
export FONTCONFIG_FILE="$FCF"
mkdir -p /tmp/fc-cache-qtb

SCRIPT="${1:-$DIR/app.py}"
exec "$PY/bin/python3" "$SCRIPT" "$@"
