# A7C II Camera Linux

在 Sony **ILCE-7CM2（A7C II，固件 2.01）** 上做只读探测、固件 dump，以及通过
SD 卡 ext2 rootfs + chroot 跑 Debian 12 / IceWM / Xvfb / VNC 的工程记录。

> 非官方独立研究，与 Sony 无隶属或授权关系。修改相机有变砖风险；本项目只做
> 只读探测和相机外的 SD rootfs，不写相机固件、设置或校准。
>
> 仓库不包含 Sony 固件、机身备份、校准数据、照片或 SD 卡备份。固件 dump
> 仅供机主本地分析，不要公开分发。

## 实测结果

| 能力 | 状态 |
|---|---|
| 服务模式只读探测 | 可用 |
| `/proc`、`/sys` 硬件信息 | 可用（只读 AArch64 worker） |
| 主固件 dump | 可用（`appFw.so` / `cpapp-b.bin` 等） |
| Debian 12 arm64 ext2 rootfs | 可用 |
| Xvfb + x11vnc | 可用 |
| **IceWM 桌面** | **可用，推荐** |
| XFCE 4.18 | 容器里成立；相机上 panel/desktop 不映射，未采用 |

相机侧实测：

- SoC：`CXD90057`，4 × ARM Cortex-A53
- 内核：`Linux 4.9.337-scel+`（Sony CE Linux 14.0.1.0）
- 可见内存：约 228.75 MiB；物理 `mem=4G`，大量保留给 CP/ISP
- 内部 `pnflasha` 约 1.82 GiB；SD 约 59.6 GiB
- `/`、`/usr` 是只读 ext2；`/cp`、`/setting`、`/system` 等是 vfat rw
- 内核 `/proc/filesystems` 有 `ext2`，**没有 ext4**
- 相机 LCD/EVF 由 CP 侧 VDF/DSI 驱动，不是标准 Linux framebuffer/DRM

实机 VNC 截图（IceWM + `top`）：

![IceWM on A7C II](results/screenshots/icewm-processes.png)

`im.elf` 约 180% CPU，`MemTotal` 228.8 MiB；这是选择 IceWM 而不是硬上 XFCE 的原因。

更多记录：`results/SUMMARY-native.txt`（硬件）、`results/DISPLAY-NOTES.md`
（显示管线）、`results/SUMMARY-firmware.txt`（dump 哈希）、`docs/xfce-attempt.md`
（XFCE 失败记录）。

## 目录

```text
run_probe_native.command   # 只读硬件探测
run_dump.command           # 只读固件 dump
run_xtest.command          # IceWM + Xvfb + VNC（推荐）
run_xfce.command           # XFCE 实验（相机上仍黑屏）
run_patch.command          # 写入 XFCE 配置/启动脚本
scripts/probe/             # 探测与 dump
scripts/chroot/            # 镜像、worker、chroot
src/                       # vendored PMCA / looktool / camera_runtime
results/                   # 摘要和截图（不含固件）
```

## 依赖与编译

PMCA、`looktool`、`camera_runtime` 和 worker 编译封装已在 `src/`，无需外部仓库；
`A7C2_REPO` 仅在改用外部 checkout 时设置。

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python scripts/chroot/build_workers.py
.venv/bin/python scripts/probe/build_probe.py
```

`requirements.txt` 固定 `ziglang==0.13.0`，worker 用 0.13 编译。

输出：

```text
build/probe_hw.so
build/xtest_chroot.so
build/start_chroot.so
build/patch_config.so
```

## 构建 ext2 镜像

仓库不包含 3 GiB 镜像和 rootfs；一条命令构建：

```bash
MKE2FS=/path/to/mke2fs ./scripts/chroot/build_image.sh
```

Docker 构建 Debian 12 + XFCE + IceWM + Xvfb + x11vnc，导出 rootfs 并生成
**ext2** 镜像 `build/a7root-3g-ext2.img`。相机没有 ext4。

写入一张**可以清空的 SD 卡**：

```bash
A7C2_IMAGE=build/a7root-3g-ext2.img \
  ./scripts/chroot/write_sd.sh /dev/diskN
```

会清空整张卡。先备份；相机可能提示“无存储卡”，因为卡上是 ext2。

## ext2 卡的启动顺序

ext2 卡插入时，相机弹出的“格式化存储卡”窗口在最顶层，会挡住 USB 模式选择。
顺序必须是：

1. 先取下 ext2 卡。
2. 相机开机，等界面起来。
3. 选择 **海量存储 / MSC**。此时没有格式化弹窗。
4. 再插入 ext2 卡。
5. 接 USB 到电脑；只连一台相机。
6. macOS 若提示“无法读取此磁盘”，点 **Ignore**，不要点 Initialize。

然后再运行 `run_xtest.command`。不要把卡先插着开机，否则格式化弹窗会先出现，
进不了 MSC 选择。macOS 需要 sudo 接管 USB。

## 运行

### 只读硬件探测

```bash
./run_probe_native.command
```

结果在 `results/native-*`。

### 只读固件 dump

```bash
./run_dump.command
```

输出在 `firmware/<时间戳>/`，`.gitignore` 已忽略。

### IceWM 桌面（推荐）

```bash
./run_xtest.command
```

```text
vnc://<相机IP>:5900
密码 a7c2
```

IceWM 会显示蓝色桌面、任务栏和 `xtest` 终端。

### XFCE（实验性，不推荐）

```bash
./run_patch.command   # 写入 XFCE 配置和启动脚本
# 冷启动相机
./run_xfce.command
```

同一份配置在 Docker 容器里正常，在相机上 `xfce4-panel` 只有 10×10，
`xfdesktop` 不映射窗口。当前用 IceWM，详见 `docs/xfce-attempt.md`。

## 停止 / 恢复

- 停止：相机关机、拔电池 1 分钟。不要直接拔 SD 卡。
- 恢复成相机卡：把备份写回，或在相机内格式化（会清掉 ext2 rootfs）。项目不改相机固件，但会替换 SD 卡文件系统。
- 相机内部 `PMHOME` 不受影响。

## 安全边界

- 只读探测/固件 dump 不写相机；chroot 只写 SD rootfs 和运行时 mount。
- 不碰 `/usr`、`/cp`、设置、校准、bootloader 或 `/etc/ld.so.preload`。
- 不要公开 Sony 固件、校准数据、照片或他人机身备份。
- 只在本人持有或获授权的设备上使用。

## 许可与致谢

本仓库原创代码用于个人研究；第三方组件（Sony-PMCA-RE、`looktool`、
`camera_runtime`、Sony 固件/商标）权利归原权利人，vendored 代码保留
`src/*/LICENSE`。不要公开分发固件 dump。

致谢：

- [QAQLeonard/a7c2-fl23-research](https://github.com/QAQLeonard/a7c2-fl23-research) — A7C II 服务模式、FL2/FL3、native worker、基础运行时
- [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) — PMCA / Senser 协议
- [YuuLuo/a7c2-service-preload](https://github.com/YuuLuo/a7c2-service-preload) — A7C II 服务模式研究
- [MDHan/a7c2-fl23-macos](https://github.com/MDHan/a7c2-fl23-macos) — macOS USB 捕获/卸载流程
