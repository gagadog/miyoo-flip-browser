# miyoo-inputd

把手柄事件转成浏览器能直接吃下的命令，通过 Unix 数据报 socket
`/tmp/qtbrowser.sock` 发送。浏览器端 `app.py` 里的 `VirtualInput` 负责接收。

不用 FIFO 是因为之前遇到过粘包/截断；数据报 socket 一条命令一个包。

## 编译

需要 aarch64 / glibc 的交叉工具链（Miyoo Flip Buildroot SDK）：

```sh
CC=/path/to/aarch64-buildroot-linux-gnu-gcc ./build.sh
```

产物 `miyoo-inputd`，推到设备：

```sh
adb push miyoo-inputd /mnt/SDCARD/App/QtBrowser/bin/
adb shell chmod +x /mnt/SDCARD/App/QtBrowser/bin/miyoo-inputd
```

## 命令协议

| 命令 | 含义 |
|---|---|
| `m <dx> <dy>` | 鼠标相对移动（像素） |
| `b <0/1> <down>` | 鼠标键：0=左键，1=右键；down=1 按下 / 0 抬起 |
| `w <dx> <dy>` | 离散滚轮（兼容旧版，浏览器仍支持） |
| `v <dx> <dy>` | 右摇杆模拟量，-100..100；浏览器按力度连续滚动 |
| `k <name>` | 键盘/动作：`Up/Down/Left/Right/Return/BackSpace/Escape/Tab`、`F1`、`F11`、`QUIT`、`TAB_CLOSE`、`TAB_NEW`、`NAV_BACK`、`NAV_FORWARD`、`ctrl+plus/minus/0` |

## 手柄映射

`input.map`（在 `App/QtBrowser/input.map`，可以在前置 UI 的设置里重绑）：

```
left_x=ABS_X
left_y=ABS_Y
right_x=ABS_RX
right_y=ABS_RY
btn_a=BTN_EAST
btn_b=BTN_SOUTH
btn_x=BTN_NORTH
btn_y=BTN_WEST
btn_l1=BTN_TL
btn_r1=BTN_TR
btn_l2=BTN_TL2
btn_r2=BTN_TR2
btn_select=BTN_SELECT
btn_start=BTN_START
```

- 左摇杆：鼠标
- 右摇杆：`v` 模拟量滚动（带 12% 死区，240ms 心跳）
- A/B：左/右键（键盘打开时由外壳解释成确认/退格）
- SELECT：`F1` 键盘，START：`F11` 全屏
- L1/R1：`ctrl+minus/plus` 缩放
- L2/R2：后退/前进
- X/Y：关标签/新标签
- **SELECT+START**：`k QUIT` 强制退出

## 注意

- 设备屏幕是 640×480，axis 范围 ±32767，`axis_pct()` 转成 -100..100。
- 坐标不在这里换算，浏览器端只按相对量移动。
- 如果换了手柄/轴，先在前置 UI 的「手柄映射」里重新捕获，或直接改 `input.map`。
