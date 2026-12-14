# -*- coding: utf-8 -*-
"""Launch the standalone voice stress bench used by ITS.

The bench intentionally runs in its own process.  It is a Tkinter application
and has its own ADB/log capture lifecycle, so importing it into the PySide6
process would make the two test engines interfere with each other.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from typing import Dict, Optional, Tuple


_PROCESS_BY_PLATFORM: Dict[str, subprocess.Popen] = {}

_BENCH_CONFIG = {
    "8295": ("8295语音压测台", "voice_bench.py"),
    "8797": ("8797语音压测台", "voice_bench.py"),
    "overseas": ("海外语音压测台", "voice_bench_overseas.py"),
}


def _project_root() -> Path:
    """Return the source root or the directory containing the frozen app."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def _platform_key(platform: str) -> str:
    value = str(platform or "").strip()
    if value not in _BENCH_CONFIG:
        raise ValueError(f"不支持的语音压测台：{value or '未设置'}")
    return value


def _find_target(platform: str) -> Tuple[str, Path, Optional[Path]]:
    root = _project_root() / "voice_bench" / platform
    if not root.is_dir():
        raise FileNotFoundError(f"未找到 {platform} 语音压测台目录：{root}")

    app_name, entrypoint = _BENCH_CONFIG[platform]

    # Frozen builds contain a separately-built child executable.  Development
    # runs use the checked-in source and the current Python environment.
    executable_names = (
        f"{app_name}.exe",
        "voice_bench.exe",
        "语音压测台.exe",
    )
    for name in executable_names:
        candidate = root / name
        if candidate.is_file():
            return "exe", candidate, None
    for candidate in sorted(root.rglob("*.exe")):
        if candidate.name.lower() != "tts_helper.exe":
            return "exe", candidate, None

    source = root / entrypoint
    if source.is_file() and not getattr(sys, "frozen", False):
        python = Path(sys.executable)
        pythonw = python.with_name("pythonw.exe")
        if pythonw.is_file():
            python = pythonw
        return "script", source, python

    if getattr(sys, "frozen", False):
        raise FileNotFoundError(
            f"发布包中没有 {platform} 语音压测台程序。请重新运行构建流程，"
            "让 GitHub Actions 先编译语音压测台子程序。"
        )
    raise FileNotFoundError(f"未找到 {platform} 语音压测台入口：{source}")


def launch(platform: str) -> Tuple[subprocess.Popen, bool, str]:
    """Start the selected bench and return ``(process, already_running, path)``."""
    key = _platform_key(platform)
    existing = _PROCESS_BY_PLATFORM.get(key)
    if existing is not None and existing.poll() is None:
        return existing, True, str(existing.args[-1] if isinstance(existing.args, (list, tuple)) else existing.args)

    kind, target, python = _find_target(key)
    if kind == "exe":
        command = [str(target)]
        cwd = str(target.parent)
    else:
        command = [str(python), str(target)]
        cwd = str(target.parent)

    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    process = subprocess.Popen(command, cwd=cwd, creationflags=creationflags)
    _PROCESS_BY_PLATFORM[key] = process
    return process, False, str(target)
