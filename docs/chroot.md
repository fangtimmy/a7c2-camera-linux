# ext2 rootfs + chroot

## 为什么是 ext2

相机内核 `/proc/filesystems` 只有 `ext2`，没有 `ext4`。Debian rootfs 需要
符号链接、权限和 Unix 元数据，exFAT 不适合，所以用 ext2 镜像。

## 镜像

Dockerfile 使用 Debian 12 arm64，安装 XFCE、Xvfb、x11vnc、IceWM、xterm、
字体和基础工具。构建：

```bash
cd scripts/chroot
docker build --platform linux/arm64 -t a7c2-chroot .
docker create --platform linux/arm64 --name a7root a7c2-chroot
docker export a7root -o rootfs.tar
docker rm a7root
```

展开 rootfs 后生成 3 GiB ext2：

```bash
mke2fs -t ext2 -O ^64bit,^extent,^metadata_csum \
  -L A7ROOT -d rootfs a7root-3g-ext2.img 3G
```

## 相机启动顺序（ext2 卡）

ext2 卡插入时，相机的“格式化存储卡”窗口在最顶层，会挡住 USB 模式选择。
正确顺序：

1. 取下 ext2 卡。
2. 相机开机，等界面起来。
3. 选择“海量存储 / MSC”。
4. 插入 ext2 卡。
5. 接 USB；macOS 提示无法读取磁盘时点 Ignore。

不要先插卡再开机，否则会先弹出格式化窗口，进不了 MSC 选择。

## 启动流程

`xtest_chroot.c` / `start_chroot.c` 通过服务模式加载到相机，随后：

1. `mount /dev/mmca /tmp/a7root`（ext2；尝试 mmca/mmca1）
2. 挂载 `proc/sys/dev/devpts/tmp/run`
3. fork 子进程、`chroot /tmp/a7root`
4. 执行 `/usr/local/bin/start-xfce.sh`
5. 父进程写结果并退出；宿主机 `hold_start.py` 保持服务会话

挂载点是 `/tmp/a7root`，因为 `/mnt` 在只读根文件系统上。

## 桌面

- **IceWM**：`xtest_chroot.c` 启动 Xvfb + icewm + xfce4-terminal + x11vnc，
  已验证可用
- **XFCE**：`start_chroot.c` 启动 Xvfb + XFCE；相机上 panel/desktop 黑屏，
  容器中正常

## VNC

x11vnc 监听 `0.0.0.0:5900`，密码文件为 `/etc/x11vnc.pass`，默认 `a7c2`。
需要相机 Wi-Fi 有 IP；用相机菜单连接 Wi-Fi 或开 AP。

## 停止

相机关机、拔电池 1 分钟。不要直接拔 SD 卡。
