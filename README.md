# Miyoo Flip Browser (Qt WebEngine)

A real web browser for the **Miyoo Flip** (RK3566, stock Buildroot). No chroot, no image replacement:
it runs from the SD card as a normal App and uses Qt WebEngine with a custom shell.

[English](#english) | [中文](#中文)

![Launcher](docs/screenshots/launcher.png)

| Browser | Chinese candidates |
|---|---|
| ![](docs/screenshots/browser.png) | ![](docs/screenshots/ime-candidates.png) |

| Speed settings |
|---|
| ![](docs/screenshots/settings-speed.png) |

---

## English

### Features

- **Display**: `QT_QPA_PLATFORM=linuxfb:fb=/dev/fb0` + software rendering.
  No X11 / Wayland / Weston required.
- **Input**: gamepad → Unix datagram socket → Qt mouse, keyboard and wheel.
- **Browser**: tabs, URL bar, on-screen keyboard, fullscreen, zoom, downloads,
  HTTP/SOCKS5 proxy, bookmarks, local HTML.
- **Chinese input**: built-in pinyin IME (jieba word frequency + pypinyin),
  scrollable candidate bar, word and single-character candidates.
- **Launcher**: launch browser / bookmarks / local HTML / settings
  (gamepad mapping, home page, proxy, speeds, zram swap, language).
- **Emu integration**: an `HTML` category for local `.html` files.

### Install

1. Download `MiyooFlip-Browser-SD.zip` from **Releases**.
2. Extract it and merge the `App`, `Emu`, `Roms` folders into the SD card root.
3. Reboot the device (or re-enter the stock UI so MainUI rescans Apps).
4. Open **浏览器** in the App list. An **HTML** category appears in Emu.

> Stock Miyoo Flip system only (RK3566). The first WebEngine start creates a cache
> and is a bit slower.

### Controls

| Context | Action |
|---|---|
| Launcher | A = OK, B = Back, D-pad = Move |
| Mouse | Left stick = pointer, A = left click, B = Back (B = Backspace when keyboard is open) |
| Scroll | Right stick scrolls continuously by deflection, both axes |
| Keyboard | SELECT / toolbar "键盘" |
| URL | Toolbar "网址" focuses and selects the URL bar and opens the keyboard; or click the URL bar then SELECT |
| Fullscreen | START / toolbar "全屏" |
| Zoom | L1 / R1 |
| Back / Forward | L2 / R2 |
| Tabs | X close, Y new |
| Force quit | SELECT + START |

On-screen keyboard: D-pad moves, A types, B backspaces. In Chinese mode, type pinyin,
press ↑ to the candidate row, ←/→ to select (the row scrolls automatically), A to commit.

### Layout

```
qtbrowser/   browser shell, launcher, launch scripts, IME, icons, Emu category
input/       miyoo-inputd (gamepad → socket) + cross-compile script
packaging/   rebuild the SD zip from an installed App/QtBrowser
docs/        screenshots
tools/       device UI recovery / IME build helpers
```

### Build / modify

The runtime (PyQt5 + Qt5 + QtWebEngine, ~460 MB) is distributed in the Release zip,
not in this repo. Extract the release to the SD card, edit `app.py` / `launcher.py`,
then push them back:

```sh
adb push app.py /mnt/SDCARD/App/QtBrowser/app.py
adb push launcher.py /mnt/SDCARD/App/QtBrowser/launcher.py
adb shell sh /mnt/SDCARD/App/QtBrowser/launch.sh
```

Cross-compile the gamepad daemon:

```sh
cd input
CC=/path/to/aarch64-buildroot-linux-gnu-gcc ./build.sh
adb push miyoo-inputd /mnt/SDCARD/App/QtBrowser/bin/miyoo-inputd
```

Regenerate the pinyin dictionary:

```sh
pip install pypinyin jieba
python3 qtbrowser/gen_pinyin.py
```

Rebuild the SD zip on Windows:

```powershell
cd packaging
.\package-release.ps1 -AppDir E:\App\QtBrowser -OutZip ..\..\MiyooFlip-Browser-SD.zip
```

### Notes

- WebEngine uses `--disable-gpu` (software raster); heavy pages are slow.
- The Chinese IME is a local, compact dictionary: no cloud input or sentence prediction.
- Hardware acceleration is not enabled; Qt6 + `eglfs_mali` is a possible future direction.
- Built for the stock 640×480 / RK3566 environment.

### Third-party / license

Original code is MIT. The Release bundle also contains Qt/Qt WebEngine (LGPLv3/GPLv3/
commercial), PyQt5 (GPLv3/commercial), Chromium, NSS, jieba, pypinyin and fonts.
See [THIRD_PARTY.md](THIRD_PARTY.md). Not affiliated with Miyoo.

---

## 中文

给 **Miyoo Flip**（RK3566，原版 Buildroot 系统）用的可上网浏览器。不是 chroot，不替换系统：
Qt WebEngine + 自写外壳，放在 SD 卡的 `App` 目录里，从原版 UI 的 App 列表直接启动。

- 显示：`QT_QPA_PLATFORM=linuxfb:fb=/dev/fb0` + 软件渲染，不依赖 X11 / Wayland / Weston
- 输入：手柄 → Unix 数据报 socket → Qt 鼠标 / 键盘 / 滚轮
- 中文：内置拼音输入法（jieba 词频 + pypinyin），候选可横向滚动
- 外壳：标签页、地址栏、屏幕键盘、全屏、下载、代理、书签、本地 HTML
- 前置 UI：启动浏览器 / 书签 / 本地 HTML / 设置（映射、主页、代理、速度、Swap、语言）

### 安装

1. 从 [Releases](https://github.com/gagadog/miyoo-flip-browser/releases) 下载 `MiyooFlip-Browser-SD.zip`
2. 解压，把 `App`、`Emu`、`Roms` 三个文件夹拖到 SD 卡根目录（合并）
3. 重启设备（或重新进入主界面，让 MainUI 重新扫描 App）
4. App 列表点「浏览器」；Emu 列表里会多一个「HTML」

> 只适用于原版 Miyoo Flip 系统（RK3566）。首次启动 WebEngine 会建缓存，稍慢。

### 按键

| 场景 | 操作 |
|---|---|
| 主界面 | A 确认，B 返回，方向键移动 |
| 鼠标 | 左摇杆移动，A 左键，B 后退（键盘打开时 B=退格） |
| 滚动 | 右摇杆按推动力度连续滚动，上下左右都支持 |
| 键盘 | SELECT / 工具栏「键盘」 |
| 网址 | 工具栏「网址」→ 全选地址栏并打开键盘；或点地址栏再 SELECT |
| 全屏 | START / 工具栏「全屏」 |
| 缩放 | L1 / R1 |
| 前进后退 | L2 / R2 |
| 标签 | X 关闭，Y 新建 |
| 强制退出 | SELECT + START |

屏幕键盘：D-pad 选键，A 输入，B 退格；中文模式下打拼音后按 ↑ 到候选，←→ 选字
（候选多时自动横向滚动），A 上屏。

### 目录

```
qtbrowser/   浏览器外壳、前置 UI、启动脚本、词库、图标、Emu 分类
input/       miyoo-inputd（手柄 → socket）+ 交叉编译脚本
packaging/   从已安装目录重新打 SD 包
docs/        截图
tools/       设备 UI 恢复 / 词库依赖
```

### 从源码修改

可执行版本依赖一套约 **460 MB** 的 PyQt5 + Qt5 + QtWebEngine 运行时，随 Release 的 zip
分发，解压到 `App/QtBrowser/runtime/`。仓库里是外壳、前置 UI、输入层、词库生成和文档。

```sh
adb push app.py /mnt/SDCARD/App/QtBrowser/app.py
adb push launcher.py /mnt/SDCARD/App/QtBrowser/launcher.py
adb shell sh /mnt/SDCARD/App/QtBrowser/launch.sh
```

重新编译手柄输入：

```sh
cd input
CC=/path/to/aarch64-buildroot-linux-gnu-gcc ./build.sh
adb push miyoo-inputd /mnt/SDCARD/App/QtBrowser/bin/miyoo-inputd
```

重新生成词库：

```sh
pip install pypinyin jieba
python3 qtbrowser/gen_pinyin.py
```

重新打 SD 包：

```powershell
cd packaging
.\package-release.ps1 -AppDir E:\App\QtBrowser -OutZip ..\..\MiyooFlip-Browser-SD.zip
```

### 已知限制

- WebEngine 用 `--disable-gpu`（软件光栅），复杂页面偏慢；640×480 日常够用
- 中文是本地迷你拼音，没有云输入/整句联想
- 硬件加速未完成（Qt6 + `eglfs_mali` 是后续方向）
- 只针对原版 Miyoo Flip 的 640×480 / RK3566 环境

### 第三方 / 许可证

自己写的代码用 MIT；Release 里还包含 Qt/Qt WebEngine（LGPLv3/GPLv3/商业）、
PyQt5（GPLv3/商业）、Chromium、NSS、jieba、pypinyin 和字体。详见
[THIRD_PARTY.md](THIRD_PARTY.md)。不是 Miyoo 官方项目，安装有风险，自行承担。
