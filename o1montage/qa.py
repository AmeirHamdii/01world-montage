"""Automatic QA gate: decode, duration, resolution, black/frozen frames, audio level, loudness, silence,
Arabic glyph coverage of captions, plus a contact sheet for a quick visual review."""
from __future__ import annotations
import json, re, subprocess
from pathlib import Path
import numpy as np
import cv2
from .common import ffmpeg, has_audio, media_duration, run
from . import audio as A
from . import textfx as T


def loudness(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    txt = r.stderr.decode("utf-8", "replace")
    m = re.findall(r"I:\s+(-?\d+\.\d+) LUFS", txt)
    tp = re.findall(r"Peak:\s+(-?\d+\.\d+) dBFS", txt)
    return (float(m[-1]) if m else None, float(tp[-1]) if tp else None)


def contact_sheet(path, out_png, cols=6, rows=3, thumb_w=240):
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idxs = np.linspace(2, max(n - 3, 3), cols * rows).astype(int)
    tiles = []
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, fr = cap.read()
        if not ok:
            fr = np.zeros((10, 10, 3), np.uint8)
        h = int(fr.shape[0] * thumb_w / fr.shape[1])
        tiles.append(cv2.resize(fr, (thumb_w, h)))
    h = max(t.shape[0] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT) for t in tiles]
    sheet = np.vstack([np.hstack(tiles[r * cols:(r + 1) * cols]) for r in range(rows)])
    cv2.imwrite(str(out_png), sheet)
    cap.release()
    return str(out_png)


def check_glyphs(text, font_name):
    cm = T._cmap(font_name)
    lat = T._cmap(T._latin_font(font_name))
    bad = sorted({c for c in text if ord(c) > 32 and ord(c) not in cm and ord(c) not in lat})
    return bad


def run_qa(path, expect_size=None, max_seconds=90, transcript=None, font="NotoKufiArabic-Black.ttf", sheet=True):
    path = Path(path)
    checks, ok = [], True

    def add(name, passed, detail="", severity="fail"):
        nonlocal ok
        checks.append({"check": name, "pass": bool(passed), "detail": detail, "severity": severity})
        if not passed and severity == "fail":
            ok = False

    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return {"ok": False, "checks": [{"check": "decode", "pass": False, "detail": "cannot open file", "severity": "fail"}]}
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    dur = n / fps if fps else 0
    add("decodes", n > 0, f"{n} frames {w}x{h} @ {fps:.1f}")
    add("duration", 3 <= dur <= max_seconds, f"{dur:.1f}s (limit {max_seconds}s)")
    if expect_size:
        add("resolution", (w, h) == tuple(expect_size), f"{w}x{h}")
    # sample frames
    idxs = np.linspace(0, n - 1, min(60, n)).astype(int)
    lum, prev, frozen, black, bright = [], None, 0, 0, 0
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok_, fr = cap.read()
        if not ok_:
            continue
        g = cv2.cvtColor(cv2.resize(fr, (96, 160)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        lum.append(g.mean())
        if g.mean() < 6:
            black += 1
        if prev is not None and np.abs(g - prev).mean() < 0.15:
            frozen += 1
        prev = g
    cap.release()
    add("no black frames", black == 0, f"{black} near-black samples", "warn" if black <= 2 else "fail")
    add("not frozen", frozen < len(idxs) * 0.2, f"{frozen} near-identical sample pairs", "warn")
    add("exposure", 25 < (np.mean(lum) if lum else 0) < 215, f"mean luma {np.mean(lum) if lum else 0:.0f}", "warn")
    if has_audio(path):
        m = A.measure_audio(path)
        lufs, tp = loudness(path)
        add("audio present", True, "")
        add("loudness", lufs is not None and -19 <= lufs <= -11, f"{lufs} LUFS (target -14)")
        add("true peak", tp is None or tp <= -0.9, f"{tp} dBFS")
        add("no clipping", not m["clipping"], "")
        add("not mostly silent", m["silence_ratio"] < 0.5, f"{m['silence_ratio']:.0%} silent", "warn")
    else:
        add("audio present", False, "no audio stream")
    if transcript:
        bad = check_glyphs(transcript, font)
        add("caption glyph coverage", not bad, f"missing glyphs: {''.join(bad)}" if bad else "all characters covered by fonts")
        add("arabic shaping engine", T.get_font(font, 40).__class__.__name__ == "FreeTypeFont" and _raqm(), "raqm (HarfBuzz) active" if _raqm() else "raqm missing: Arabic letters would not join")
    res = {"ok": ok, "file": str(path), "duration": round(dur, 2), "checks": checks}
    if sheet:
        res["contact_sheet"] = contact_sheet(path, path.with_suffix(".contact.png"))
    return res


def _raqm():
    from PIL import features
    return features.check("raqm")


def verify(path, duration=None, size=None, fps=None, audio=None, lufs=None, max_mb=None, tol_sec=0.3):
    """Check a finished render against what was promised. Each check reports property, expected, measured, delta and tolerance.
    A value that cannot be read fails as `not_measured` (never passes silently). Only the expectations you pass are checked.
    (Idea from the public ffmpeg-skill 'probe first, verify last' contract; own code.)"""
    path = Path(path)
    res = []

    def put(prop, expected, measured, tol, kind="equal"):
        if measured is None:
            res.append({"property": prop, "expected": expected, "measured": None, "delta": None, "tolerance": tol, "status": "not_measured", "pass": False})
            return
        if kind == "equal":
            delta, okk = 0 if measured == expected else 1, measured == expected
        elif kind == "max":
            delta, okk = round(measured - expected, 3), measured <= expected
        else:
            delta = round(measured - expected, 3); okk = abs(delta) <= tol
        res.append({"property": prop, "expected": expected, "measured": measured, "delta": delta, "tolerance": tol, "status": "pass" if okk else "fail", "pass": bool(okk)})

    exists = path.is_file() and path.stat().st_size > 0
    put("file", "non-empty", "non-empty" if exists else "missing or empty", 0)
    if not exists:
        return {"ok": False, "file": str(path), "checks": res}
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if cap.isOpened() else 0
    f = cap.get(cv2.CAP_PROP_FPS) if cap.isOpened() else 0
    w, h = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))) if cap.isOpened() else (0, 0)
    cap.release()
    if duration is not None:
        d = media_duration(path)
        put("duration_s", float(duration), round(d, 3) if d > 0 else None, tol_sec, "tol")
    if size is not None:
        put("size", list(size), [w, h] if w and h else None, 0)
    if fps is not None:
        put("fps", float(fps), round(f, 3) if f > 0 else None, 0.05, "tol")
    if audio is not None:
        put("audio_stream", bool(audio), bool(has_audio(path)), 0)
    if lufs is not None:
        l, _ = loudness(path) if has_audio(path) else (None, None)
        put("loudness_lufs", float(lufs), l, 1.5, "tol")
    if max_mb is not None:
        put("file_mb", float(max_mb), round(path.stat().st_size / 1e6, 2), 0, "max")
    put("frames_decodable", ">0", n if n > 0 else None, 0) if n <= 0 else res.append({"property": "frames_decodable", "expected": ">0", "measured": n, "delta": 0, "tolerance": 0, "status": "pass", "pass": True})
    return {"ok": all(c["pass"] for c in res), "file": str(path), "checks": res}
