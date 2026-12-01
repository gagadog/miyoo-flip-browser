#!/bin/bash
set -e
apt-get install -y -qq python3-pypinyin >/dev/null 2>&1 || true
if ! python3 -c "import pypinyin" 2>/dev/null; then
    python3 -m pip install --break-system-packages -q pypinyin
fi
python3 -c "import pypinyin; print('ok', pypinyin.__version__)"
