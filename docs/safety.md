# 安全边界

## 会做什么

- 服务模式只读文件读取
- 只读 AArch64 worker（读 `/proc`、`/sys`）
- SD 卡 ext2 rootfs 的挂载、chroot、启动 Xvfb/IceWM/VNC
- 写入 SD 卡上的 rootfs 配置和脚本

## 不会做什么

- 不写 `/usr`、`/cp`、设置、校准、bootloader、kernel
- 不开 `/etc/ld.so.preload`
- 不写相机内存或任意 flash
- 不发布 Sony 固件、校准、照片或他人机身备份

## 风险

- 相机没有 recovery/fastboot；改坏启动链可能只能送修
- 229 MiB 内存、无 swap；完整桌面可能卡顿
- 服务模式/worker 是未公开接口，固件更新后偏移可能失效
- VNC 密码是弱密码；只在可信网络使用
- 不要把 ext2 卡当相机照片卡；相机可能提示“无存储卡”
