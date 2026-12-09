"""Clip artwork for the timeline page: a filmstrip of a video clip and a waveform of an audio clip.

Both are drawn from the file itself with ffmpeg and cached on disk by (path, file time, range, size),
so zooming and redrawing the page never re-decodes the same frames. Nothing here runs unless the
editor server asks for an image, and nothing changes an existing feature or a default.
"""
from __future__ import annotations

import hashlib
import io
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .common import ffmpeg

MAX_N = 14          # frames in one strip
MAX_W = 1600        # pixels in one waveform
MAX_H = 200


def cache_dir(work) -> Path:
    d = Path(work) / "thumbs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _key(*parts) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:24]


def _cached(d: Path, key: str, make) -> bytes:
    p = d / f"{key}.png"
    if p.is_file() and p.stat().st_size > 0:
        return p.read_bytes()
    data = make()
    tmp = p.with_suffix(".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, p)
    return data


def _frame(path: Path, t: float, h: int) -> Image.Image | None:
    """One frame at time t, scaled to height h, as RGB. None when the file has no picture there."""
    try:
        raw = subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(path),
                              "-frames:v", "1", "-vf", f"scale=-2:{h}", "-f", "image2pipe", "-vcodec", "png", "-"],
                             capture_output=True, timeout=60).stdout
        if not raw:
            return None
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        return None


def strip(path, t0: float, t1: float, n: int = 6, h: int = 72, work=None) -> bytes:
    """A horizontal strip of `n` frames taken evenly from [t0, t1), at height h. PNG bytes."""
    p = Path(path)
    n = max(1, min(MAX_N, int(n)))
    h = max(24, min(MAX_H, int(h)))
    t0, t1 = float(t0), float(t1)
    if t1 <= t0:
        t1 = t0 + 0.05
    d = cache_dir(work)

    def make():
        frames = []
        for i in range(n):
            t = t0 + (t1 - t0) * (i + 0.5) / n
            im = _frame(p, t, h)
            if im is None:
                im = Image.new("RGB", (max(2, int(h * 0.6)), h), (18, 40, 46))
            frames.append(im)
        w = sum(f.width for f in frames) or 1
        out = Image.new("RGB", (w, h), (18, 40, 46))
        x = 0
        for f in frames:
            out.paste(f, (x, 0))
            x += f.width
        buf = io.BytesIO()
        out.save(buf, "PNG", optimize=True)
        return buf.getvalue()

    return _cached(d, _key("strip", p, p.stat().st_mtime, round(t0, 3), round(t1, 3), n, h), make)


def wave(path, t0: float, t1: float, w: int = 600, h: int = 64, work=None) -> bytes:
    """The waveform of one clip's own audio range, drawn as a PNG. Empty (transparent) when there is no sound."""
    p = Path(path)
    w = max(8, min(MAX_W, int(w)))
    h = max(16, min(MAX_H, int(h)))
    t0, t1 = float(t0), float(t1)
    dur = max(0.05, t1 - t0)
    d = cache_dir(work)

    def make():
        raw = b""
        try:
            raw = subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", str(p),
                                  "-vn", "-ac", "1", "-ar", "1000", "-f", "s16le", "-"],
                                 capture_output=True, timeout=60).stdout
        except Exception:
            raw = b""
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        if len(raw) >= 2:
            a = np.frombuffer(raw[: len(raw) // 2 * 2], np.int16).astype(np.float32) / 32768.0
            per = max(1, len(a) // w)
            mid = h / 2.0
            for x in range(w):
                seg = a[x * per:(x + 1) * per]
                if not len(seg):
                    continue
                lo, hi = float(seg.min()), float(seg.max())
                dr.line([(x, mid - hi * mid * 0.94), (x, mid - lo * mid * 0.94)], fill=(143, 214, 196, 230))
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=True)
        return buf.getvalue()

    return _cached(d, _key("wave", p, p.stat().st_mtime, round(t0, 3), round(t1, 3), w, h), make)
