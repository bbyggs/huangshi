# MuMu 画面读取器

这是 Windows 上的只读起步版：它持续读取 MuMu 模拟器窗口，显示实时预览和实际帧率；按 **S** 保存当前画面，按 **Q** 或关闭窗口退出。它不会点击游戏或发送触控。

## 运行

需要 Python 3 和 Pillow。先打开 MuMu，再在 PowerShell 运行：

```powershell
python -m pip install Pillow
python .\read_mumu_screen.py
```

默认目标是每秒 5 帧。可以调整目标帧率和保存目录：

```powershell
python .\read_mumu_screen.py --fps 8 --save-dir .\captures
```

读取的是屏幕上可见的 MuMu 窗口区域。请让 MuMu 保持打开且不要被其他窗口遮挡；预览器会放在屏幕右侧。第一版先确认画面采集稳定，后续再增加卡牌、圣水、塔血和兵种识别。
