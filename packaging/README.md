# 打包 SD 安装包

`package-release.ps1` 从一台已经能正常运行的设备/挂载目录重新生成
`MiyooFlip-Browser-SD.zip`：

- 只复制运行所需文件（app、launcher、脚本、`bin/miyoo-inputd`、`runtime/`、词库、图标）
- 排除 `home/` 缓存、`browser.log`、旧 PortMaster `qtwebbrowser/`、`QtWebBrowser.sh.disabled`
- 用 `qtbrowser/settings.example.json` 生成干净的 `settings.json`
- 放入 `qtbrowser/emu/HTML`（Emu 分类）和 `packaging/Roms/HTML`（示例页）
- 生成根目录 `README.txt`，zip 根就是 SD 根（`App/`、`Emu/`、`Roms/`）

## 用法

Windows PowerShell：

```powershell
cd packaging
.\package-release.ps1 -AppDir E:\App\QtBrowser -OutZip ..\MiyooFlip-Browser-SD.zip
```

`-AppDir` 指向 SD 卡上的 `App\QtBrowser`（必须包含 `runtime\pyqt5`）。
脚本只读源目录，不会修改设备。

## 注意

- zip 里不含用户书签、代理、缓存。
- 运行时体积大，压缩后约 180 MB；GitHub Release 支持直接上传。
- 目标卡必须是原版系统的 SD 卡布局：`/mnt/SDCARD/App`、`/mnt/SDCARD/Emu`、
  `/mnt/SDCARD/Roms`。
