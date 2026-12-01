#!/usr/bin/env python3
# make_icons.py —— 从 icon-master.png 生成 App / Emu 两种尺寸
#
# App 列表图标：80x80（和 PortMaster 一致，74~80 都可以）
# Emu 分类图标：135x150（和 GBA/FC 等分类图标一致，正方形居中留透明边）
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "icon-master.png")
if not os.path.exists(SRC):
    SRC = os.path.join(HERE, "icon.png")

im = Image.open(SRC).convert("RGBA")

# App: 80x80
app = im.resize((80, 80), Image.LANCZOS)
app.save(os.path.join(HERE, "icon.png"), optimize=True)

# Emu: 和 MPV 的 mpv.png 一致：130x130 画布，80x80 图案放在 (25,10)
emu = os.path.join(HERE, "emu", "HTML")
os.makedirs(emu, exist_ok=True)
canvas = Image.new("RGBA", (130, 130), (0, 0, 0, 0))
canvas.alpha_composite(app, (25, 10))
canvas.save(os.path.join(emu, "ic-HTML.png"), optimize=True)

print("app 80x80, emu 130x130 (art 80x80 at 25,10)")
