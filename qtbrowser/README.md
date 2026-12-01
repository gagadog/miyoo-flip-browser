# Qt WebEngine 浏览器（Miyoo Flip）

> 位置：`/mnt/SDCARD/App/QtBrowser/`
> App 列表里显示为 **浏览器**

## 为什么用这个方案

原版系统没有 X11/Wayland 客户端栈；Mali 的 Wayland 后端依赖 weston 9 已删除的 `wl_drm`，
Firefox/GTK 在 Weston 下拿不到 EGL → 黑屏。Qt 的 eglfs 在这台机器上也只能设模式、
扫不出画面（日志 `Setting mode for screen DSI1` 成功但屏幕黑）。

**最终可用组合**：`QT_QPA_PLATFORM=linuxfb:fb=/dev/fb0` + `QT_QUICK_BACKEND=software`，
直接写 framebuffer、软件渲染，实测正常出图（含中文）。

## 结构

```
/mnt/SDCARD/App/QtBrowser/
├── config.json           label = 浏览器
├── icon.png              App 图标（80×80，和其他 App 一致）
├── icon-master.png       图标原图（256×256，重新生成用）
├── emu/HTML/ic-HTML.png  Emu 里的 HTML 分类图标（130×130，和 MPV 一样大）
├── launch.sh             入口（无参数→前置 UI；带 URL→直接开浏览器）
├── launcher.py           前置 UI（首页/书签/本地 HTML/设置）
├── app.py                浏览器本体（标签页/键盘/全屏/下载/代理/中文输入）
├── pinyin.json           中文输入词库（约 650 KB，2.8 万拼音键 / 3.5 万词）
├── input.map             手柄映射（可在设置里重绑）
├── settings.json         主页 / 代理 / swap / 语言 / 书签
├── pyqt-launch.sh        运行环境（Qt 插件/平台/WebEngine 路径/字体）
├── bin/miyoo-inputd      手柄 → socket 命令（鼠标/滚轮/按键/退出）
└── runtime/pyqt5/        Python 3.9 + PyQt5 + Qt5 + WebEngine + 依赖（Release 包内，约 460 MB）
```

旧 PortMaster 的 `QtWebBrowser.sh` 已从成品中移除（依赖 control.txt，点了会黑屏）。

## 前置 UI（App 列表点「浏览器」）

- 首页：`启动浏览器 / 书签 / 打开本地 HTML / 设置 / 退出`
- 设置：`手柄映射 / 主页 / 代理 / 速度 / Swap / 语言`
- 手柄映射：14 项（四根摇杆轴 + 8 个按键），选中按 A 捕获，可一键恢复默认
- 速度：鼠标速度、滚动速度各 5 档（0.5x ~ 2x），下次启动浏览器生效
- 主页：屏幕键盘输入，自动补 `https://`
- 代理：一个输入框直接填 `host:port`，选 HTTP / SOCKS5 / 关闭
- Swap：zram 关闭 / 256 / 512 / 1024 / 2048 MB，即时生效
- 书签：列表上下选，A 打开，可增删（自带屏幕键盘）
- 本地 HTML：只扫描 `/mnt/SDCARD/Roms/HTML`（不存在会自动创建）
- 语言：中文 / English，立即生效（UI 重建）

> UI 自身的导航按键固定（A=BTN_EAST 确认，B=BTN_SOUTH 返回），不受 `input.map` 影响，
> 避免映射改坏后进不去设置。

## 浏览器功能与按键

| 功能 | 操作 |
|---|---|
| 标签页 | 右上 `+` 新建，标签 `×` 关闭（Ctrl+T / Ctrl+W） |
| 地址栏 | 点一下会全选旧网址；按 SELECT 或工具栏「网址」呼出键盘，OK/Enter 导航 |
| 屏幕键盘 | **SELECT** / 工具栏「键盘」/ F1 |
| 键盘导航 | D-pad 选键，A=输入，B=退格，START=回车 |
| 中文输入 | 键盘左上「EN」按钮切到「中文」；打拼音后按 **↑** 到候选，**←→** 选字，**A** 上屏 |
| 全屏 | **START** / 工具栏「全屏」/ F11（工具栏、标签栏、`+`、键盘一起隐藏） |
| 鼠标 | 左摇杆移动，A=左键，B=后退（键盘打开时 B=退格） |
| 滚动 | 右摇杆推多少滚多快，上下 / 左右都支持（速度可在设置里调） |
| 缩放 | L1 缩小 / R1 放大 / Ctrl+± / Ctrl+0 复位 |
| 前进后退 | L2 / R2 |
| 关闭/新建标签 | X / Y |
| 下载 | 网页触发下载 → 自动存 `/mnt/SDCARD/Downloads`（重名加 `_1`） |
| 强制退出 | **SELECT+START** 或进程结束 → 自动回原版 UI |

中英文按钮在键盘最左边。打拼音后候选会变成一排按钮：按 **↑** 上去，**←→** 选字，**A** 上屏；
候选多的时候候选条会自动左右滚动。候选栏空的时候按 ↑ 会走到「中/英」按钮，A 切换。

## 启动

UI 里点 **浏览器**；或：

```sh
adb shell sh /mnt/SDCARD/App/QtBrowser/launch.sh
```

Emu 里的 **HTML** 分类（`/mnt/SDCARD/Emu/HTML`，rom 目录 `/mnt/SDCARD/Roms/HTML`）
走 `launch.sh <文件>`，直接开浏览器。

日志：`/mnt/SDCARD/App/QtBrowser/browser.log`（含启动/退出时间、错误）

## 自检 / 调试

```sh
# 9 秒后截屏并退出（不需要人看屏幕）
adb shell "BROWSER_ALLOW_SHOT=1 BROWSER_SHOT=/tmp/s.png timeout 30 sh /mnt/SDCARD/App/QtBrowser/launch.sh"
adb pull /tmp/s.png

# 带键盘启动 / 直接全屏 / 换首页
BROWSER_START_KB=1
BROWSER_START_FULLSCREEN=1
BROWSER_HOME=https://example.com

# 中文输入自检：打开键盘，输入 nihao，候选栏出现「你好」
BROWSER_KB_PINYIN=nihao
# 再提交到当前网页输入框（需要页面里有 input 且已聚焦）
BROWSER_KB_COMMIT=1
```

## 已知限制

- WebEngine 用 `--disable-gpu`（软件光栅），复杂页面偏慢；640×480 日常够用
- 中文输入是内置迷你拼音：单字 + 约 3.5 万常用词，无联想/云输入
- xkb 只带 `us`（加了 `pc/inet/srvr_ctrl/keypad/altwin` 依赖文件）
- 没有硬件加速；Qt5 eglfs 在这台机器上出不了画面（Qt6 + eglfs_mali 是后续方向）

## 踩坑记录

| 问题 | 解决 |
|---|---|
| `/usr` 是 8 MB overlay 且满 | 所有资源放 SD，用 `qt.conf` 指过去 |
| WebEngine 找不到 `resources/*.pak` | `qt.conf` 同时放 `bin/` 和 `libexec/` |
| 网页显示成源码/CSS 文本 | 同上（缺 UA 样式表资源导致） |
| 启动崩溃 `libsoftokn3.so` | 从 Debian 拷整套 `nss/` 到 `lib/` |
| 键盘无响应 | 补 `symbols/{inet,srvr_ctrl,keypad,altwin}`，设 `XKB_CONFIG_ROOT` |
| exFAT 无软/硬链接 | tar `-h --hard-dereference`，解压后补 soname 副本 |
| 从文件管理器启动黑屏 | 原版 `QtWebBrowser.sh` 依赖 PortMaster；已禁用，用 `launch.sh` |
| FIFO 传手柄命令粘包 | 改成 Unix 数据报 socket `/tmp/qtbrowser.sock` |
| 映射页焦点不跟随滚动 | 焦点移动后 `ensureWidgetVisible` |
| 列表里按方向键只在按钮间跑 | 每页显式焦点顺序表，列表用 `currentRow` |
| 中文候选只能上屏一个字 | 词库值用 `|` 分隔候选（词是整体），不是按字拆 |
| 右键菜单叠一堆且关不掉 | linuxfb 上禁用右键菜单（App 级过滤 + NoContextMenu），B 改为后退 |
| 退出时偶发 `Segmentation fault` | `app.exec_()` 返回后直接 `os._exit()`，UI 由 `launch.sh` 恢复 |
| 右摇杆滚轮无效 | `QWheelEvent` 之前只填了 pixelDelta、angleDelta 为 0；改成模拟量速度 + 16ms 定时连续滚 |
| 右摇杆只能一格一格滚 | inputd 发 `v <dx> <dy>` 模拟量，浏览器按力度每 16ms 滚一次 |
| 地址栏点不动、键盘输入进不去 | 合成鼠标事件不会触发“点击聚焦”，手动 `setFocus`；点地址栏全选，第一个字替换旧网址 |
