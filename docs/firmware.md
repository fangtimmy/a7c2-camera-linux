# 固件 dump

## 允许的范围

只对本人持有的相机做只读读取；不发布、不出售、不公开分发 Sony 固件。
仓库不包含任何固件二进制。

## 方法

`scripts/probe/dump_firmware.py` 通过服务模式的 Jiritsu 文件读取：

- `/cp/cpapp-b.bin`
- `/usr/bin/im.elf`
- `/usr/lib/libJiritsu.so`
- `/usr/lib/appFw.so`

100 MB 的 `appFw.so` 需要把 USB 等待预算提高到 900 秒。脚本只读，不写相机。

## stock 2.01 基准

本机 dump 得到的哈希与仓库 `src/fl23/core.py` 的 `ORIGINAL` 一致：

```text
appFw.so     99,960,744  2ea02f7ecbc5bb917316fe8ef4ce5ffd87eb66efaae78ba2ce11420552df539b
cpapp-b.bin  18,090,880  f5a477588698ef965748903b8959a39ce4f59ffd4aee4d4234ef1670f56a1428
```

说明该机身是原厂 2.01，不是 FL23/LUT 修改过的状态。

## 文件类型

- `appFw.so`：ELF 64-bit AArch64 shared object
- `cpapp-b.bin`：裸 ARM 代码（`file` 报 data）
- `im.elf`：AArch64 ELF executable
- `libJiritsu.so`：AArch64 ELF shared object

原始 NAND 分区（`/dev/nflasha*`）没有 dump；它们是块设备，需要另写只读
block-device worker。
