"""Export settings: the size, frame rate and quality an export renders at, separate from the project.

The project keeps its own canvas size; an export can render the same timeline at 4K (K4) without
touching the project. Nothing here changes a default: no preset means the project renders as it does today.
"""
from __future__ import annotations

import copy
import re
import subprocess

from .common import ffmpeg, video_size

PRESETS = {"native": "زي المشروع", "k4": "K4"}


def resolve(doc: dict, preset: str = "native", fps=None, crf=None) -> dict:
    """The numbers one export will render with, and whether it enlarges smaller sources."""
    s = doc["settings"]
    pw, ph = int(s["w"]), int(s["h"])
    w, h = pw, ph
    if preset == "k4":
        w, h = (2160, 3840) if ph > pw else (3840, 2160)
    elif preset not in PRESETS:
        raise ValueError(f"unknown export preset {preset!r}")
    out = {"preset": preset, "w": w, "h": h,
           "fps": float(fps or s["fps"]), "crf": int(crf if crf is not None else 20),
           "project_w": pw, "project_h": ph}
    out["enlarged"] = w > pw or h > ph
    out["sources_below"] = _sources_below(doc, w, h)
    return out


def _sources_below(doc: dict, w: int, h: int) -> int:
    """How many video sources are smaller than the export size, so an export never claims more detail than it has."""
    n = 0
    for m in (doc.get("media") or {}).values():
        if m.get("kind") != "video":
            continue
        try:
            mw, mh = video_size(m["path"])
        except Exception:
            continue
        if mw < w or mh < h:
            n += 1
    return n


def doc_for(doc: dict, settings: dict | None) -> dict:
    """A copy of the timeline that renders at the export size. The original is never touched."""
    st = settings or {}
    d = copy.deepcopy(doc)
    if not st or st.get("preset", "native") == "native" and not st.get("fps") and st.get("crf") in (None, 20):
        return d
    s = d["settings"]
    s["w"], s["h"] = int(st.get("w") or s["w"]), int(st.get("h") or s["h"])
    if st.get("fps"):
        s["fps"] = float(st["fps"])
    return d


def probe(path) -> dict:
    """Width, height and frame rate of a rendered file, read back from ffmpeg."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    txt = r.stderr.decode("utf-8", "replace")
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", txt)
    f = re.search(r"(\d+(?:\.\d+)?) fps", txt)
    if not m:
        raise RuntimeError("no video stream found in " + str(path))
    return {"w": int(m.group(1)), "h": int(m.group(2)), "fps": float(f.group(1)) if f else 0.0}
