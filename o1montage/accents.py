"""Accents over a finished video, driven by word timings: keyword punch and hand-drawn draw-on strokes.

No zoom, no rotation, no scale pulse. Punch = one big word on a brand plate that fades in with a small rise at the moment it is spoken.
Stroke = a coral hand-drawn mark (underline, circle, box, arrow-less) that draws itself on in about a second around a box you give.
Everything is placed inside the reel safe area. Ideas only from public reel analysis; all code is original.
"""
from __future__ import annotations
import json, re, subprocess
from pathlib import Path
import numpy as np, cv2
from . import textfx as T
from .common import ffmpeg, hex2rgb, load_brand, ease_out_cubic, ease_in_out
from .asr import _norm

SAFE = (0.06, 0.12, 0.94, 0.80)   # x0, y0, x1, y1 as fractions: keeps clear of platform UI
SHAPES = ("underline", "circle", "box", "scribble")


# ---------- word timings ----------
def load_words(path):
    """Read word timings: JSON list or {"words": [...]}, items {w|word|text, start, end}; or lines 'start end word' (TSV/space)."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(path)
    txt = p.read_text(encoding="utf-8").strip()
    out = []
    if txt[:1] in "[{":
        d = json.loads(txt)
        d = d.get("words", d) if isinstance(d, dict) else d
        for x in d:
            w = x.get("w") or x.get("word") or x.get("text")
            out.append({"w": str(w), "start": float(x["start"]), "end": float(x["end"])})
    else:
        for ln in txt.splitlines():
            parts = ln.strip().split(None, 2)
            if len(parts) == 3:
                out.append({"w": parts[2], "start": float(parts[0]), "end": float(parts[1])})
    if not out:
        raise ValueError("no words found in the words file")
    for a, b in zip(out, out[1:]):
        if b["start"] < a["start"] - 1e-6:
            raise ValueError(f"word timings must go forward in time (problem near '{b['w']}')")
    for w in out:
        if w["end"] < w["start"]:
            raise ValueError(f"word '{w['w']}' ends before it starts")
    return out


def find_word(words, text, nth=1):
    key = _norm(text)
    hits = [w for w in words if _norm(w["w"]) == key]
    if len(hits) < nth:
        raise ValueError(f"word '{text}' (occurrence {nth}) not found in the word timings")
    return hits[nth - 1]


# ---------- items ----------
def _anchor(it, words):
    if "word" in it:
        if not words:
            raise ValueError("an item uses 'word' but no word timings were given (--words)")
        w = find_word(words, it["word"], int(it.get("nth", 1)))
        return w["start"], w["end"], w["w"]
    if "at" in it:
        return float(it["at"]), float(it["at"]), it.get("text", "")
    raise ValueError("each item needs 'word' (a spoken word) or 'at' (seconds)")


def parse_items(items, words):
    out = []
    for i, it in enumerate(items or []):
        kind = it.get("type")
        if kind not in ("punch", "stroke"):
            raise ValueError(f"item {i + 1}: type must be punch or stroke")
        s, e, w = _anchor(it, words)
        d = dict(it, kind=kind, start=s + float(it.get("delay", 0)), word_end=e, spoken=w)
        if kind == "punch":
            d["text"] = it.get("text") or w
            if not str(d["text"]).strip():
                raise ValueError(f"item {i + 1}: punch needs text or a spoken word")
            d["end"] = max(e + 0.15, d["start"] + float(it.get("min_dur", 0.7))) + float(it.get("hold", 0))
        else:
            if it.get("shape", "circle") not in SHAPES:
                raise ValueError(f"item {i + 1}: shape must be one of {', '.join(SHAPES)}")
            b = it.get("box")
            if not (isinstance(b, (list, tuple)) and len(b) == 4 and all(0 <= float(v) <= 1 for v in b)):
                raise ValueError(f"item {i + 1}: stroke needs box [x, y, w, h] as fractions of the frame (0 to 1)")
            d["dur"] = float(it.get("dur", 1.0))
            d["end"] = d["start"] + d["dur"] + float(it.get("hold", 1.2))
        out.append(d)
    return out


# ---------- drawing ----------
def stroke_path(shape, box, W, H, seed=1, rtl=True):
    """Polyline (N,2) of a hand-drawn mark in pixels. Slight wobble so it reads as drawn, not vector."""
    x, y, w, h = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    rng = np.random.default_rng(seed)
    n = 140
    t = np.linspace(0, 1, n)
    if shape == "underline":
        px = x + t * w; py = y + h + 6 * np.sin(t * 5 + seed) + t * h * 0.04
        if rtl:
            px = x + w - t * w
    elif shape == "circle":
        a = -np.pi / 2 + t * 2 * np.pi * 1.12 * (-1 if rtl else 1)
        r = 1 + 0.07 * np.sin(t * 6 + seed) + 0.10 * t
        px = x + w / 2 + (w * 0.56) * np.cos(a) * r; py = y + h / 2 + (h * 0.60) * np.sin(a) * r
    elif shape == "box":
        c = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x - w * 0.02, y - h * 0.02]], float)
        if rtl:
            c = np.array([[x + w, y], [x, y], [x, y + h], [x + w, y + h], [x + w * 1.02, y - h * 0.02]], float)
        seg = np.linspace(0, len(c) - 1, n)
        i = np.minimum(seg.astype(int), len(c) - 2); f = (seg - i)[:, None]
        pts = c[i] * (1 - f) + c[i + 1] * f
        px, py = pts[:, 0], pts[:, 1]
    else:  # scribble: three zig-zag passes
        k = 3
        px = x + (np.abs(((t * k * 2) % 2) - 1)) * w * (1 if not rtl else 1)
        py = y + t * h
        if rtl:
            px = x + w - (px - x)
    px = px + rng.normal(0, 0.9, n).cumsum() * 0.15
    py = py + rng.normal(0, 0.9, n).cumsum() * 0.15
    return np.stack([px, py], 1)


def draw_stroke(layer, pts, frac, color, width):
    n = max(2, int(len(pts) * frac))
    for i in range(1, n):
        k = i / len(pts)
        wd = max(2, int(width * (0.55 + 0.45 * np.sin(np.pi * min(1, k * 1.15)))))   # pressure: thin ends, firm middle
        cv2.line(layer, tuple(int(v) for v in pts[i - 1]), tuple(int(v) for v in pts[i]), (*color, 255), wd, cv2.LINE_AA)


def punch_layer(text, W, H, brand, size=0.085, max_w=0.86):
    col_t, col_p, col_c = hex2rgb(brand["sand"]), hex2rgb(brand["petrol"]), hex2rgb(brand["coral"])
    wd = T.render_word(text, brand["font_display"], int(H * size), fill=col_t, stroke=0)
    ph, pw = wd.shape[0], wd.shape[1]
    padx, pady = int(H * 0.028), int(H * 0.016)
    cw, ch = pw + 2 * padx, ph + 2 * pady + int(H * 0.012)
    if cw > W * max_w:   # shrink to fit, never crop
        s = W * max_w / cw
        wd = cv2.resize(wd, (int(pw * s), int(ph * s)), interpolation=cv2.INTER_AREA)
        ph, pw = wd.shape[:2]
        cw, ch = pw + 2 * padx, ph + 2 * pady + int(H * 0.012)
    card = T.rounded_rect(cw, ch, int(H * 0.022), col_p, 242)
    T.alpha_over_rgba(card, wd, padx, pady)
    bar_h = max(4, int(H * 0.006))
    card[ch - bar_h - int(H * 0.008):ch - int(H * 0.008), int(cw * 0.18):int(cw * 0.82), :3] = col_c
    card[ch - bar_h - int(H * 0.008):ch - int(H * 0.008), int(cw * 0.18):int(cw * 0.82), 3] = 255
    return card


def _clamp(cx, cy, w, h, W, H):
    x0, y0, x1, y1 = SAFE
    cx = min(max(cx, x0 * W + w / 2), x1 * W - w / 2)
    cy = min(max(cy, y0 * H + h / 2), y1 * H - h / 2)
    return cx, cy


def frame_overlay(frame_rgb, t, items, cache, brand):
    H, W = frame_rgb.shape[:2]
    for k, it in enumerate(items):
        if not it["start"] <= t < it["end"]:
            continue
        u = t - it["start"]
        if it["kind"] == "punch":
            if k not in cache:
                cache[k] = punch_layer(it["text"], W, H, brand, float(it.get("size", 0.085)))
            lay = cache[k]
            a_in = min(1.0, u / 0.14); a_out = min(1.0, (it["end"] - t) / 0.15)
            rise = (1 - ease_out_cubic(a_in)) * H * 0.018
            px, py = it.get("pos", [0.5, 0.5])
            cx, cy = _clamp(px * W, py * H + rise, lay.shape[1], lay.shape[0], W, H)
            T.blend(frame_rgb, lay, int(cx - lay.shape[1] / 2), int(cy - lay.shape[0] / 2), min(a_in, a_out))
        else:
            if k not in cache:
                cache[k] = stroke_path(it.get("shape", "circle"), it["box"], W, H, int(it.get("seed", 1)), it.get("dir", "rtl") == "rtl")
            lay = np.zeros((H, W, 4), np.uint8)
            col = hex2rgb(brand.get(it.get("color", "coral"), it.get("color", "#FF8A70")) if not str(it.get("color", "coral")).startswith("#") else it["color"])
            draw_stroke(lay, cache[k], ease_in_out(min(1.0, u / it["dur"])), col, max(5, int(H * float(it.get("width", 0.007)))))
            fade = min(1.0, (it["end"] - t) / 0.25)
            T.blend(frame_rgb, lay, 0, 0, fade)


def apply(video, out, items, words=None, brand=None):
    brand = brand or load_brand()
    its = parse_items(items, words)
    if not its:
        raise ValueError("no accent items given")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(video)
    W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{fps}", "-i", "-", "-i", str(video),
           "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "veryfast", "-c:a", "copy", "-shortest", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache, n = {}, 0
    try:
        while True:
            ok, f = cap.read()
            if not ok:
                break
            rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
            frame_overlay(rgb, n / fps, its, cache, brand)
            p.stdin.write(rgb.tobytes()); n += 1
    finally:
        cap.release(); p.stdin.close(); p.wait()
    if p.returncode:
        raise RuntimeError("ffmpeg failed")
    return {"output": str(out), "frames": n, "items": [{"type": i["kind"], "start": round(i["start"], 2), "end": round(i["end"], 2), "word": i["spoken"]} for i in its]}
