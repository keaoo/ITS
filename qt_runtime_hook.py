# -*- coding: utf-8 -*-
"""Make bundled Qt DLLs discoverable before ITS imports PySide6."""

from __future__ import annotations

import os
import sys


if sys.platform == "win32":
    _dll_handles = []
    _roots = []
    for _base in (
        getattr(sys, "_MEIPASS", ""),
        os.path.dirname(sys.executable),
    ):
        if not _base:
            continue
        _roots.extend((
            _base,
            os.path.join(_base, "PySide6"),
            os.path.join(_base, "shiboken6"),
            os.path.join(_base, "PySide6", "Qt6"),
        ))

    _seen = set()
    for _path in _roots:
        _path = os.path.abspath(_path)
        if _path in _seen or not os.path.isdir(_path):
            continue
        _seen.add(_path)
        try:
            _dll_handles.append(os.add_dll_directory(_path))
        except (AttributeError, OSError):
            pass
        # Keep compatibility with native libraries that still use PATH lookup.
        if _path not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = _path + os.pathsep + os.environ.get("PATH", "")
