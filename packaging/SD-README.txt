Miyoo Flip 浏览器（Qt WebEngine）开箱包
========================================

安装
----
1. 解压后，把 App、Emu、Roms 三个文件夹拖到 SD 卡根目录。
   提示合并/覆盖时选“是”。
2. 重启设备（或重新进入主界面，让 MainUI 重新扫描 App）。
3. App 列表里点「浏览器」；Emu 列表里会多一个「HTML」分类。

目录
----
App/QtBrowser/         浏览器本体和运行时
Emu/HTML/              Emu 里的 HTML 分类（图标/启动脚本）
Roms/HTML/index.html   本地 HTML 示例

按键
----
主界面：A 确认，B 返回，方向键移动。
浏览器：
  左摇杆  鼠标
  A       左键
  B       后退（键盘打开时=退格）
  右摇杆  按推动力度连续滚动，上下左右都支持
  SELECT  屏幕键盘
  START   全屏
  L1/R1   缩小/放大
  L2/R2   后退/前进
  X/Y     关闭标签/新建标签
  SELECT+START  强制退出浏览器
  工具栏「网址」  全选地址栏并直接打开键盘，输入网址后按 OK 导航

屏幕键盘：
  D-pad 选键，A 输入，B 退格。
  中文模式：打拼音后按 ↑ 到候选，←→ 选字（候选多时自动横向滚动），A 上屏。
  键盘左上角「EN / 中文」按钮切换输入法。

设置（浏览器首页 → 设置）
------------------------
手柄映射 / 主页 / 代理（HTTP、SOCKS5）/ 速度（鼠标、滚动 0.5x~2x）/
Swap（zram）/ 语言（中文、English）。

注意
----
- 仅适用于原版 Miyoo Flip 系统（RK3566）。
- 首次启动 WebEngine 会创建缓存，稍慢；以后正常。
- 本地 HTML 放到 /mnt/SDCARD/Roms/HTML，即可在 Emu → HTML 里打开。
- 包内是干净配置：无代理、无个人书签，主页百度，速度 1x。
- 卸载：删除 App/QtBrowser 和 Emu/HTML 即可；Roms/HTML 看需要保留。
- 源码与更新见项目的 GitHub 仓库。

不是 Miyoo 官方项目，安装有风险，自行承担。
