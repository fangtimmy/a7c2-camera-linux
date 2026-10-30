# 架构与硬件摘要

## 设备

- 机型：Sony ILCE-7CM2（A7C II）
- 固件：2.01
- SoC：`CXD90057`（设备树 `cxd,cxd90057`）
- CPU：4 × ARM Cortex-A53（part `0xd04`, rev 2）
- 内核：`Linux 4.9.337-scel+`，Sony CE Linux 14.0.1.0，2025-10-11 构建
- 可见内存：约 228.75 MiB；`mem=4G`，大量 `memrsv` 保留给 CP/ISP

## 存储

- `pnflasha` 总约 1.82 GiB：`/` 16 MiB ext2 ro，`/usr` 770 MiB ext2 ro，
  `/cp` 64 MiB vfat rw，`/setting` 20 MiB，`/system` 75 MiB，`/log` 300 MiB，
  `/tmp` `/etc` `/var` 共用 12 MiB rw
- SD `mmca` 约 59.6 GiB
- 内核支持 ext2、vfat、squashfs、fuse；**没有 ext4**

## 显示

相机 LCD/EVF 不由标准 Linux fbdev/DRM 直接驱动：

- AP 侧 `appFw.so` 有自研 `ux::gfxeng`（GraphicsEngine/WidgetSystem/Sprite），
  负责画 UI/OSD
- CP 侧 `cpapp-b.bin` 有 VDF/FrameBufferManager，负责把 OSD 与 YUV/RAW 混合，
  通过 MIPI DSI 驱动 Panel/EVF，或输出 HDMI/SDI
- `im.elf` 映射 `/dev/mem`、`/dev/stream2`、`/dev/uipc`
- 证据字符串：`OutV 5:Panel 6:EVF 7:HDMI 8:SDI`、`UpdateOSD`、
  `VDF_SEL`、`[DSI]CMD_DCS`、`[PNL]panel_set_backlight`

详见 [`results/DISPLAY-NOTES.md`](../results/DISPLAY-NOTES.md)。

## 服务模式

- 普通 MSC：`054C:0E8A`
- 认证后服务模式：`054C:0336`
- 服务认证使用固定预置密钥的 challenge-response；通过后可以读文件、
  写 `/tmp/jiritsu`，并触发原生 `libJit.so` 加载
- 项目只使用只读文件读取和只读 worker；不写固件/设置

## 相机侧限制

- 229 MiB 内存、无 swap，完整 XFCE 非常吃紧
- `/tmp` 只有 12 MiB（与 `/etc`、`/var` 共用）
- `/mnt` 在只读根文件系统上，chroot 挂载点用 `/tmp/a7root`
- 没有 recovery/fastboot；改坏启动链基本只能送修
