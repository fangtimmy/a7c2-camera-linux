# XFCE 尝试记录

## 结果

- **容器中**：同一份 Debian 12 + XFCE 4.18 + Xvfb 配置工作正常，
  panel、Applications 菜单、桌面图标都显示。
- **相机上**：`xfce4-session`、`xfwm4`、`xfce4-panel`、`xfdesktop` 进程都启动，
  但 `xfce4-panel` 只有 `10x10`，`xfdesktop` 不映射窗口，VNC 整屏黑。
- `xfwm4` 报 `Unsupported GL renderer (llvmpipe ...)`。
- 预置 `/root/.config` 并 `xfce4-panel -r` / `xfdesktop --reload` 后仍然无效。
- **IceWM** 在同一环境下正常，说明 Xvfb/x11vnc/GTK 不是根因。

## 结论

XFCE 在这台相机的 229 MiB 环境/相机内核上仍有未定位的 panel/desktop 初始化问题。
继续排查需要读 panel 的实际 stderr 和配置加载路径，收益不高。

推荐使用 IceWM：

```bash
./run_xtest.command
```

截图：

- `results/screenshots/icewm.png` — 相机上 IceWM 正常
- `results/screenshots/container-xfce.png` — 容器里 XFCE 正常
