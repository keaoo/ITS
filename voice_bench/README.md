# ITS 语音压测台（策略一）

8295、8797 和海外语音压测台都作为独立进程运行。ITS 的“语音压测台（独立工具）”按当前车型平台启动 8295/8797；“海外语音压测台”是单独入口，不依赖车型平台选择。这样可以保留原工具的 Tkinter 界面、ADB 连接、日志采集和结果文件，同时避免与 ITS 主进程的 PySide6 界面及现有语音测试引擎互相影响。

开发模式下，“工具 → 语音压测台（独立工具）”会用当前 Python 环境启动 `voice_bench/<平台>/voice_bench.py`；“工具 → 海外语音压测台”会启动 `voice_bench/overseas/voice_bench_overseas.py`。

发布模式下，先执行：

```powershell
python build_voice_benches.py
python -m PyInstaller --clean --noconfirm ITS.spec
```

GitHub Actions 已按这个顺序自动构建。最终下载包内会包含三个可独立运行的语音压测台 EXE，目标电脑不需要安装 Python。
