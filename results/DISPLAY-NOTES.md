# A7C II 显示路径分析（离线，只读）

基于 `firmware/20261029-103749/` 的 `appFw.so`、`cpapp-b.bin`、`im.elf`、`libJiritsu.so`，
以及 `results/native-20261029-102801/` 的 `/proc`、`/proc/self/maps`。

## 一句话

AP 侧的 `appFw.so` 用自研 UX Engine 画 UI/OSD；通过 OSD transfer/VDF 把画面交给
CP 侧的 `cpapp-b.bin`；CP 的 VDF 把 OSD 与 YUV/RAW 混合，再通过 MIPI DSI 驱动
LCD/EVF，或通过 HDMI/SDI 输出。

```text
appFw.so (AP, AArch64)
  ux::gfxeng::GraphicsEngine / WidgetSystem / Sprite / TextSprite
  drawFramebuffer(), setScreenRotate()
        │
        │ osd_transfer_sender / sendWidgetInfoToOsdTransfer
        │ VDF OSD / DRAWINFO / YC OUT
        ▼
/dev/stream, /dev/stream2, /dev/uipc, shared memory
        │
        ▼
cpapp-b.bin (CP, raw ARM)
  VDF: E_UpdOsd / E_UpdYuv / E_Vfxmix / E_Out_V
  CpOsdTransSetCpWidgetInfo
        │
        ├── DSI DCS / LP11 / PRE_ON / ON / OFF
        │      └── LCD panel / OLED EVF
        ├── SET_PANEL_OUT / BACKLIGHT / CONTRAST / COLOR / REVERSE
        └── hdmitx / SDI / SDIEXT
```

## 证据

### AP 侧：自研 UI 框架

`appFw.so` 里能看到：

```text
_ZN2ux6gfxeng14GraphicsEngine15drawFramebufferEv
_ZN2ux6gfxeng14GraphicsEngine15setScreenRotateE...
_ZN2ux6gfxeng12WidgetSystem... updateFrame / notifyDraw / createLayer
_ZN2ux6gfxeng6Sprite... / TextSprite...
osd_transfer_sender
sendWidgetInfoToOsdTransfer
start_osd_transfer_to_remote_control
vdf_set_disp_brightness_lcd / vdf_set_disp_brightness_evf
vdf_disp_set_monitor_lut
vdf_draw_focus_lock_frame
vdf_get_panel_aspect
calc_degree_rotate
update_display_orientation
```

`appFw.so` 的 `DT_NEEDED` 里没有 `libdrm`、Wayland、X11、EGL/GLES；UI 是
Sony 自研的 `ux::gfxeng` 软件渲染框架，不是标准 Linux 桌面/DRM 合成器。

### AP ↔ CP：OSD / VDF 传递

`appFw.so` 的 pin 定义：

```text
_INFRA_PIN_ATOM(VDF, DRAWINFO, OUT, 0)
_INFRA_PIN_ATOM(VDF, HDMIVIDEO, OUT, 0)
_INFRA_PIN_ATOM(VDF, OSD, INOUT, 0)
_INFRA_PIN_ATOM(VDF, YC, OUT, 0/1/2)
_INFRA_PIN_ATOM(MPGRM, OSD, INOUT, 0)
```

CP 侧：

```text
[AppSequencer] sendWidgetInfoToOsdTransfer widget count : %d
(CpOsdTransSetCpWidgetInfo) ...
[VDF]E_UpdOsd / E_UpdOsdCb
[VDF]E_UpdYuv / E_UpdYuvCb
[VDF]E_Vfxmix / E_VfxmixCb
[VDF]E_Out_V / H_Out_V
[VDF]0_OsdPin / 0_RawPin / 0_Rec_V / 0_Sub0Pin / 0_Sub1Pin / 0_Sub2Pin
```

所以 AP 负责“画 UI”，CP 负责“把 OSD 和图像混合并输出”。

### CP 侧：显示输出和面板控制

`cpapp-b.bin` 里的 debug 命令直接列出输出目标：

```text
OutV            5:Panel 6:EVF 7:HDMI 8:SDI 9:SDIEXT
UpdateOSD      15:Panel 16:EVF 17:HDMI 18:SDI
UpdateYUV/RAW   0:Panel 1:EVF 2:HDMI 3:SDI 4:SDIEXT
PinRecv        10:YC(Sub0) 11:YC(Sub1) 12:YC(Sub2) 13:RAW 14:OSD
VDF_SEL [0x00:PinMem 0x01:Panel 0x02:EVF 0x04:HDMI 0x10:SDI_EXT 0x40:SDI]
```

面板/EVF：

```text
[DSI]CMD_DCS / CMD_LP11 / CMD_PRE_ON / CMD_ON / CMD_OFF / REG / REG_V
[PNL]panel_out_set_dev / panel_out_set_rev / panel_set_backlight
[PNL]panel_set_backlight_vph
[PNL]oled panel device soft rst on/off
[PNL]EVF_DD_EN = H/L
[EVF]disp_evf_set_oled_orbit Addres:%x SetData:%x
[PanelEvf] temp / CALDAC / thermistor
```

亮度/色彩：

```text
[DISP] SET_PANEL_OUT
[DISP] SET_PANEL_BACKLIGHT
[DISP] SET_PANEL_BRIGHTNESS
[DISP] SET_PANEL_CONTRAST
[DISP] SET_PANEL_COLOR
[DISP] SET_PANEL_REVERSE
```

HDMI/SDI：

```text
hdmitx %s %s
disp_clk / dp / dp_rgb / bit_width
[ADF] HDMI audio/video monitor
```

这说明 CP 固件负责：

- DSI 面板初始化与时序（DCS/LP11/PRE_ON/ON/OFF）
- LCD 背光、对比度、颜色、反转
- OLED EVF 的温度补偿和亮度
- OSD 与 YUV/RAW 的混合（Vfxmix）
- Panel/EVF/HDMI/SDI/SDIEXT 的输出选择
- HDMI TX 和外部输出时钟

### 内核设备

`/proc/devices` 里有：

```text
29 fb
81 video4linux
240 gpio / pcidma
251 ldec / uipc / backup / dma330
249 stream / stream2
254 uio
```

`im.elf` 的 `/proc/self/maps` 里实际映射了：

```text
/dev/stream2   (大块共享/图像缓冲，约 4 GB 虚拟映射)
/dev/uipc
/dev/mem
```

`appFw.so` 里出现 `/dev/stream`。所以 AP↔CP 的图像/OSD 传递很可能是
`stream`/`stream2` + `uipc` 共享内存，而不是普通 `/dev/fb0` 直接刷屏。

## 显示启动流程（推断）

1. CP 上电运行 `cpapp-b.bin`，`VDF::BootInit()` 初始化显示框架。
2. CP 通过 DSI `PRE_ON`/`ON` 初始化和点亮 LCD/EVF 面板，设置背光/对比度/颜色。
3. AP 启动 `im.elf`，加载 `appFw.so`，UX Engine 创建 Widget/Sprite/Layer。
4. UX Engine `drawFramebuffer()` 把 UI 画进 OSD 缓冲，`osd_transfer_sender` 把
   widget/OSD 信息送到 CP。
5. CP 的 `CpOsdTransSetCpWidgetInfo` / `VdfCmdUpdateOsd` 接收 OSD，`Vfxmix` 与
   YUV/RAW 混合，`OutV` 选择 Panel/EVF/HDMI/SDI 输出。
6. 每个 VSYNC/帧更新时，CP 更新 OSD 和 YUV/RAW，驱动面板扫描输出。

## 对“竖屏显示”的解释

`appFw.so` 有：

```text
GraphicsEngine::setScreenRotate(...)
model::presenter_controller_manager::update_display_orientation(...)
calc_degree_rotate [IN] exif=%d, panel=%d, setting=%d, mirror=%d, panel_angle=%d
```

所以竖屏修改不是旋转整个 Linux framebuffer，而是让 UX Engine/OSD 按面板方向
旋转拍摄信息图层；菜单不转，是因为只改了拍摄信息/OSD 的显示方向路径。

## 还没确认的部分

- `ldec` 字符设备的具体作用（没有驱动源码，不能只凭名字断定）。
- CP 的 DSI 时序、面板型号、分辨率、初始化表；这些在 `cpapp-b.bin` 的
  DSI 命令表/面板参数里，需要进一步反汇编。
- AP 的 OSD 缓冲格式和 `stream2` 共享内存布局；需要结合 `appFw.so` 的
  `osd_transfer_sender` / VDF 结构进一步分析。
