"""Shortcuts so the editor opens from an icon instead of a terminal.

Each shortcut runs `01world-montage ui`, which serves the editor and opens the browser. Nothing is installed
system-wide: the files are written where the user asks, and removing them undoes the whole thing.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

LINUX = """[Desktop Entry]
Type=Application
Name=01 World Montage
Comment=محرر المونتاج بتاع 01 World
Exec={python} -m o1montage ui
Icon={icon}
Terminal=false
Categories=AudioVideo;Video;
"""
WINDOWS = """@echo off
rem 01 World Montage - opens the editor in the browser
"{python}" -m o1montage ui
"""
MAC = """#!/bin/sh
# 01 World Montage - opens the editor in the browser
"{python}" -m o1montage ui
"""


def target(kind: str, folder) -> Path:
    folder = Path(folder)
    return {"linux": folder / "01world-montage.desktop",
            "windows": folder / "01world-montage.cmd",
            "mac": folder / "01world-montage.command"}[kind]


def write(kind: str, folder, python: str | None = None, icon: str = "") -> Path:
    """Write one shortcut and return its path. `kind` is linux, windows or mac."""
    py = python or sys.executable
    p = target(kind, folder)
    p.parent.mkdir(parents=True, exist_ok=True)
    body = {"linux": LINUX, "windows": WINDOWS, "mac": MAC}[kind].format(python=py, icon=icon)
    p.write_text(body, encoding="utf-8", newline="\n")
    if kind in ("linux", "mac"):
        os.chmod(p, 0o755)
    return p


def desktop_folder() -> Path:
    """Where shortcuts usually go on this machine."""
    home = Path.home()
    for name in ("Desktop", "سطح المكتب", "Bureau"):
        d = home / name
        if d.is_dir():
            return d
    return home


def all_for_this_platform(folder=None) -> list[Path]:
    if sys.platform.startswith("win"):
        kind = "windows"
    elif sys.platform == "darwin":
        kind = "mac"
    else:
        kind = "linux"
    return [write(kind, folder or desktop_folder())]
