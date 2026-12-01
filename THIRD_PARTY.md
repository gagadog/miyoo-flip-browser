# 第三方组件与许可证说明

本仓库里自己写的源码（`app.py`、`launcher.py`、`miyoo-inputd.c`、脚本等）使用 MIT。

Release 里的 `MiyooFlip-Browser-SD.zip` 额外打包了一套运行时，包含多个第三方组件。
它们**不是** MIT，分发/修改时需要遵守各自许可证：

| 组件 | 用途 | 许可证（以官方为准） |
|---|---|---|
| Qt 5.15 / Qt WebEngine | 浏览器内核、界面 | LGPLv3 / GPLv3 / 商业许可；WebEngine 还包含 Chromium 及其第三方许可证 |
| PyQt5 | Python Qt 绑定 | GPLv3 / 商业许可（Riverbank） |
| Chromium | WebEngine 内核 | BSD 风格 + 大量第三方许可证 |
| NSS | WebEngine TLS/证书 | MPL 2.0 |
| jieba | 中文词频 | MIT |
| pypinyin | 汉字转拼音 | MIT |
| 文泉驿微米黑 / 正黑 | 中文字体 | Apache 2.0 / GPLv3 + 字体例外（以字体目录内说明为准） |
| DejaVu Sans | 符号字体 | Bitstream Vera / DejaVu 许可 |
| Unifont | 兜底符号字体 | GPLv2+ + 字体例外 |
| 应用图标 | App / Emu 图标 | 由项目作者提供 |

注意：

- 因为 Release 捆绑了 **PyQt5（GPLv3/商业）**，整个 Release 包应按 GPLv3 兼容方式分发；
  仓库里的 MIT 只覆盖自己写的源码。
- Qt/PyQt 的完整许可证文本和版权声明在运行时目录及 PyQt5 wheel 内，分发时请一并保留。
- 如果你要商业分发，请自行购买 Qt/PyQt 商业许可，或替换为兼容的运行时。
- 本项目与 Miyoo 官方无关。

以上只是整理，不构成法律意见。
