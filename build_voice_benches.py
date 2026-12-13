# -*- coding: utf-8 -*-
"""Build the 8295/8797 voice stress benches as standalone Windows apps.

The output is staged under ``build/voice_benches``.  ``ITS.spec`` copies that
directory into the final ITS package, allowing the PySide6 host and Tkinter
benches to remain isolated processes.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
DEFAULT_DIST = ROOT / "build" / "voice_benches"
WORK_ROOT = ROOT / "build" / "voice_bench_work"
SPEC_ROOT = ROOT / "build" / "voice_bench_specs"

PLATFORM_DATA = {
    "8295": (
        "config.json",
        "commands.json",
        "car_signal_map.json",
    ),
    "8797": (
        "config.json",
        "commands.json",
        "car_signal_map.json",
        "reply_expect.json",
        "_ocr.ps1",
    ),
}


def build_platform(platform: str, dist_root: Path) -> Path:
    source_dir = ROOT / "voice_bench" / platform
    entrypoint = source_dir / "voice_bench.py"
    if not entrypoint.is_file():
        raise FileNotFoundError(f"Missing voice bench entrypoint: {entrypoint}")

    name = f"{platform}语音压测台"
    platform_dist = dist_root / platform
    work_dir = WORK_ROOT / platform
    spec_dir = SPEC_ROOT / platform

    # These locations contain only generated output for one platform.
    shutil.rmtree(platform_dist, ignore_errors=True)
    shutil.rmtree(work_dir, ignore_errors=True)
    shutil.rmtree(spec_dir, ignore_errors=True)
    platform_dist.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    spec_dir.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--contents-directory",
        ".",
        "--name",
        name,
        "--distpath",
        str(platform_dist),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(spec_dir),
        "--paths",
        str(source_dir),
        "--hidden-import",
        "pythoncom",
        "--hidden-import",
        "pywintypes",
        "--hidden-import",
        "win32com.client",
        "--hidden-import",
        "zstandard",
    ]
    if platform == "8797":
        command.extend((
            "--hidden-import",
            "tts_helper",
            "--collect-all",
            "edge_tts",
        ))
    command.append(str(entrypoint))

    print(f"\n[voice-bench] Building {platform}...")
    subprocess.run(command, cwd=ROOT, check=True)

    app_dir = platform_dist / name
    executable = app_dir / f"{name}.exe"
    if not executable.is_file():
        raise FileNotFoundError(f"PyInstaller output was not found: {executable}")

    for filename in PLATFORM_DATA[platform]:
        shutil.copy2(source_dir / filename, app_dir / filename)

    print(f"[voice-bench] Ready: {executable}")
    return executable


def main() -> int:
    parser = argparse.ArgumentParser(description="Build ITS standalone voice stress benches")
    parser.add_argument(
        "--platform",
        choices=("8295", "8797", "all"),
        default="all",
        help="bench to build (default: all)",
    )
    parser.add_argument(
        "--dist-dir",
        type=Path,
        default=DEFAULT_DIST,
        help="staging directory consumed by ITS.spec",
    )
    args = parser.parse_args()

    selected = PLATFORM_DATA if args.platform == "all" else (args.platform,)
    for platform in selected:
        build_platform(platform, args.dist_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
