#!/bin/bash
set -e
apt-get install -y -qq python3-jieba >/dev/null 2>&1 || true
if ! python3 -c "import jieba" 2>/dev/null; then
    python3 -m pip install --break-system-packages -q jieba
fi
python3 -c "import jieba; jieba.initialize(); print('jieba ok', len(jieba.dt.FREQ))"
