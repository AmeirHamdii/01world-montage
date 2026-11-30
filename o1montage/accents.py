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
            d["text"] = (it.get("text") or w).strip(" .,:;!?؟،؛\"'«»()")
            if not str(d["text"]).strip():
                raise ValueError(f"item {i + 1}: punch needs text or a spoken word")
            d["end"] = max(e + 0.15, d["start"] + float(it.get("min_dur", 0.7))) + float(it.get("hold", 0))
            if "until" in it:   # set by --replace-caption: stay until the pill it covers is gone
                d["end"] = float(it["until"])
        else:
            if it.get("shape", "circle") not in SHAPES:
                raise ValueError(f"item {i + 1}: shape must be one of {', '.join(SHAPES)}")
            b = it.get("box")
            if not (isinstance(b, (list, tuple)) and len(b) == 4 and all(0 <= float(v) <= 1 for v in b)):
                raise ValueError(f"item {i + 1}: stroke needs box [x, y, w, h] as fractions of the frame (0 to 1)")
            d["dur"] = float(it.get("dur", 1.0))
            _color(it.get("color", "coral"), load_brand())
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


def punch_layer(text, W, H, brand, size=0.085, max_w=0.86, min_wh=None):
    col_t, col_p, col_c = hex2rgb(brand["sand"]), hex2rgb(brand["petrol"]), hex2rgb(brand["coral"])
    wd = T.render_word(text, brand["font_display"], int(H * size), fill=col_t, stroke=0)
    ys, xs = np.nonzero(wd[..., 3] > 8)           # trim the font's empty padding so the plate hugs the word
    if len(ys):
        wd = wd[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ph, pw = wd.shape[0], wd.shape[1]
    padx, pady = int(H * 0.028), int(H * 0.016)
    cw, ch = pw + 2 * padx, ph + 2 * pady + int(H * 0.012)
    if cw > W * max_w:   # shrink to fit, never crop
        s = W * max_w / cw
        wd = cv2.resize(wd, (int(pw * s), int(ph * s)), interpolation=cv2.INTER_AREA)
        ph, pw = wd.shape[:2]
        cw, ch = pw + 2 * padx, ph + 2 * pady + int(H * 0.012)
    ox = oy = 0
    if min_wh:   # must fully cover the caption pill it replaces
        mw, mh = int(min_wh[0]), int(min_wh[1])
        ox, oy = max(0, (mw - cw) // 2), max(0, (mh - ch) // 2)
        cw, ch = max(cw, mw), max(ch, mh)
    card = T.rounded_rect(cw, ch, int(H * 0.022), col_p, 255 if min_wh else 242)
    T.alpha_over_rgba(card, wd, padx + ox, pady + oy)
    bar_h = max(4, int(H * 0.006))
    card[ch - bar_h - int(H * 0.008):ch - int(H * 0.008), int(cw * 0.18):int(cw * 0.82), :3] = col_c
    card[ch - bar_h - int(H * 0.008):ch - int(H * 0.008), int(cw * 0.18):int(cw * 0.82), 3] = 255
    return card


def _clamp(cx, cy, w, h, W, H):
    x0, y0, x1, y1 = SAFE
    cx = min(max(cx, x0 * W + w / 2), x1 * W - w / 2)
    cy = min(max(cy, y0 * H + h / 2), y1 * H - h / 2)
    return cx, cy


def _color(c, brand):
    """A brand colour name (coral, mint, sand...) or #RRGGBB."""
    c = str(c)
    if c in brand and str(brand[c]).startswith("#"):
        return hex2rgb(brand[c])
    if re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return hex2rgb(c)
    raise ValueError(f"unknown colour '{c}': use a brand colour name or #RRGGBB")


def auto_punch(words, n=3, min_gap=3.0, skip_start=0.8):
    """Pick up to n words worth a punch: numbers first, then the longest words, at least min_gap seconds apart.
    A suggestion from the reviewed text; you can always list the words yourself."""
    from .textfx import parse_number
    if n <= 0:
        return []
    scored, seen = [], {}
    for w in words:
        t = _norm(w["w"])
        seen[t] = seen.get(t, 0) + 1
        numeric = parse_number(w["w"]) is not None
        if w["start"] < skip_start or (not numeric and len(t) < 4):
            continue
        scored.append(((numeric, len(t)), w, seen[t]))
    picked = []
    for _, w, nth in sorted(scored, key=lambda x: x[0], reverse=True):
        if all(abs(w["start"] - p[0]["start"]) >= min_gap for p in picked):
            picked.append((w, nth))
        if len(picked) >= n:
            break
    return [{"type": "punch", "word": w["w"], "nth": nth}
            for w, nth in sorted(picked, key=lambda x: x[0]["start"])]


def frame_overlay(frame_rgb, t, items, cache, brand):
    H, W = frame_rgb.shape[:2]
    for k, it in enumerate(items):
        if not it["start"] <= t < it["end"]:
            continue
        u = t - it["start"]
        if it["kind"] == "punch":
            if k not in cache:
                cache[k] = punch_layer(it["text"], W, H, brand, float(it.get("size", 0.085)), min_wh=it.get("cover_px"))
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
            col = _color(it.get("color", "coral"), brand)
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


# ---------- crowding check and auto placement ----------
BAND = (0.20, 0.78)     # content block, as fractions of frame height
GAP_720 = 24            # minimum gap between elements, in pixels at 720 px frame width


def _bg(cap, n=36, scale=0.25):
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fr = []
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int((k + 0.5) / n * max(total - 1, 1)))
        ok, f = cap.read()
        if ok:
            fr.append(cv2.resize(f, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA))
    return np.median(np.stack(fr), 0).astype(np.int16)


def _shapes(frame_bgr, scale):
    """Filled outlines of anything with a clear edge (cards, pills, text blocks), so static content counts as occupied."""
    g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(frame_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (3, 3), 0)
    e = cv2.Canny(g, 25, 75)
    e = cv2.morphologyEx(e, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    cs, _ = cv2.findContours(e, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros(g.shape, np.uint8)
    cv2.drawContours(out, cs, -1, 1, -1)
    return out


def occupancy(video, windows, thr=10, scale=0.25, gap_720=GAP_720):
    """One mask per (t0, t1) window: pixels where the existing video has content (differs from the clip's background), grown by the gap.
    Masks are at `scale` of the frame."""
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; W = cap.get(3)
    bg = _bg(cap, scale=scale)
    g = int(round(gap_720 * W / 720 * scale))
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(g, 0) + 1, 2 * max(g, 0) + 1))
    out = []
    for t0, t1 in windows:
        m = np.zeros(bg.shape[:2], np.uint8)
        t = t0
        while t <= t1 + 1e-6:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
            ok, f = cap.read()
            if ok:
                d = np.abs(cv2.resize(f, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA).astype(np.int16) - bg).max(2)
                m |= (d > thr).astype(np.uint8)
                m |= _shapes(f, scale)      # also content that never changes (a card that is on screen the whole clip)
            t += 0.2
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        out.append(cv2.dilate(m, ker) if g > 0 else m)
    cap.release()
    return out


def _bbox_px(it, W, H, brand):
    if it["kind"] == "punch":
        lay = punch_layer(it["text"], W, H, brand, float(it.get("size", 0.085)), min_wh=it.get("cover_px"))
        w, h = lay.shape[1], lay.shape[0]
        px, py = it.get("pos", [0.5, 0.5])
        cx, cy = _clamp(px * W, py * H, w, h, W, H)
        return cx - w / 2, cy - h / 2, w, h
    b = it["box"]; pad = max(5, H * float(it.get("width", 0.007))) * 1.5
    pts = stroke_path(it.get("shape", "circle"), b, W, H, int(it.get("seed", 1)), it.get("dir", "rtl") == "rtl")
    x0, y0, x1, y1 = pts[:, 0].min() - pad, pts[:, 1].min() - pad, pts[:, 0].max() + pad, pts[:, 1].max() + pad
    return x0, y0, x1 - x0, y1 - y0


def crowding(video, items, words=None, brand=None, auto_place=False):
    """Check every item against what is already on screen. Returns a list of reports; with auto_place, punch items that
    collide get a free vertical position inside the content band (item['pos'] updated) when one exists."""
    brand = brand or load_brand()
    its = parse_items(items, words) if items and "kind" not in items[0] else items
    cap = cv2.VideoCapture(str(video)); W, H = int(cap.get(3)), int(cap.get(4)); cap.release()
    scale = 0.25
    reports = []
    for it in its:   # replace-caption plans first: they can lengthen the item
        if it["kind"] == "punch" and it.get("keep_caption"):
            it["dropped"] = True
        elif it["kind"] == "punch" and it.get("replace"):
            it["plan"] = replace_plan(video, it, brand)
    masks = occupancy(video, [(i["start"], i["end"]) for i in its], scale=scale)
    for it, m in zip(its, masks):
        base = {"type": it["kind"], "word": it["spoken"], "start": round(it["start"], 2), "end": round(it["end"], 2)}
        if it.get("dropped"):
            reports.append({**base, "problems": [], "dropped": "the caption pill carries meaning (keep_caption), so the punch word is removed", "failed": False}); continue
        if it.get("plan") is not None:
            pl = it["plan"]
            reports.append({**base, "problems": [] if pl["ok"] else [pl["problem"]], "replaces_pill": pl.get("pill_px"), "plate_px": pl.get("plate_px"),
                            "failed": not pl["ok"]})
            continue
        x, y, w, h = _bbox_px(it, W, H, brand)
        def hit(x_, y_):
            a, b2 = max(0, int(y_ * scale)), min(m.shape[0], int((y_ + h) * scale) + 1)
            c, d = max(0, int(x_ * scale)), min(m.shape[1], int((x_ + w) * scale) + 1)
            return int(m[a:b2, c:d].sum())
        r = {"type": it["kind"], "word": it["spoken"], "start": round(it["start"], 2), "end": round(it["end"], 2),
             "box_px": [round(x), round(y), round(w), round(h)], "problems": []}
        if y < BAND[0] * H - 1 or y + h > BAND[1] * H + 1:
            r["problems"].append(f"outside the content band ({int(BAND[0] * 100)}% to {int(BAND[1] * 100)}% of height)")
        n = hit(x, y)
        if n and it["kind"] == "punch":
            r["problems"].append(f"closer than {GAP_720}px (at 720 wide) to existing content")
            free = None
            for yy in sorted(np.arange(BAND[0] * H, BAND[1] * H - h, 6), key=lambda v: abs(v - y)):
                if not hit(x, yy):
                    free = yy; break
            if free is not None:
                r["free_center_y"] = round((free + h / 2) / H, 3)
                if auto_place:
                    it["pos"] = [it.get("pos", [0.5, 0.5])[0], (free + h / 2) / H]
                    r["moved_to"] = it["pos"]
            else:
                r["free_center_y"] = None
        elif n:   # strokes are meant to touch the thing they mark: report the contact, never move them
            r["note"] = "touches existing content (expected for a stroke that marks an element)"
        r["failed"] = it["kind"] == "punch" and bool(r["problems"]) and "moved_to" not in r
        reports.append(r)
    return reports


# ---------- replace the caption pill ----------
def _raw(cap, bg, t, fps, scale=0.25, thr=10, outlines_only=False):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, f = cap.read()
    if not ok:
        return None
    if outlines_only:   # soft glows and shadows do not count as content for the 24 px rule, outlines and text do
        return cv2.morphologyEx(_shapes(f, scale), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    d = np.abs(cv2.resize(f, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA).astype(np.int16) - bg).max(2)
    m = (d > thr).astype(np.uint8) | _shapes(f, scale)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def replace_plan(video, it, brand, scale=0.25):
    """Find the caption pill that is on screen when this punch word is spoken and plan to take its place: same centre, the plate
    covers the whole pill for the pill's whole time on screen, and keeps the 24 px gap (at 720 wide) from everything else.
    Returns {"ok": bool, "problem": str|None, ...}. A pill is a wide, short, rounded label (width at least 2.6x its height)."""
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(video)
    W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    bg = _bg(cap, scale=scale)
    sc = 1 / scale
    t0, t1 = it["start"], it["end"]
    def masks(a, b):
        out, t = [], a
        while t <= b + 1e-6:
            m = _raw(cap, bg, t, fps, scale, outlines_only=True)
            if m is not None:
                out.append((t, m))
            t += 0.1
        return out
    ms = masks(max(0, t0 - 0.1), t1)
    if not ms:
        cap.release(); return {"ok": False, "problem": "no frames in the item window"}
    # pills: closed outlines that are wide and short, inside the content band (found on the full-size frame at the middle of the window)
    tm = ms[len(ms) // 2][0]
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(tm * fps)); ok, fr = cap.read()
    g0 = cv2.GaussianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    e0 = cv2.morphologyEx(cv2.Canny(g0, 30, 90), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(e0, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cands = []
    for c in cs:
        x, y, w, h = cv2.boundingRect(c)
        if 0.022 * H <= h <= 0.075 * H and w >= 2.6 * h and w >= 0.22 * W and BAND[0] * H <= y and y + h <= BAND[1] * H:
            if not any(abs(x - a) < 0.02 * W and abs(y - b) < 0.02 * H for a, b, _, _ in cands):
                cands.append((x, y, w, h))
            else:   # keep the outer outline of a double edge
                cands = [(min(a, x), min(b, y), max(w, cw), max(h, ch)) if abs(x - a) < 0.02 * W and abs(y - b) < 0.02 * H else (a, b, cw, ch) for a, b, cw, ch in cands]
    if not cands:
        cap.release(); return {"ok": False, "problem": "no caption pill on screen at this word"}
    want = it.get("pos", [0.5, 0.7])[1] * H
    px, py, pw, ph = min(cands, key=lambda c: abs(c[1] + c[3] / 2 - want))
    pad = 0.0025 * H
    bx0, by0, bx1, by1 = px - pad, py - pad, px + pw + pad, py + ph + pad
    ref = g0[int(by0):int(by1), int(bx0):int(bx1)].astype(np.float32)
    def same(t):   # the pill is still there when its own pixels look like they did at the word
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, f2 = cap.read()
        if not ok:
            return False
        cur = cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY)[int(by0):int(by1), int(bx0):int(bx1)].astype(np.float32)
        return cur.shape == ref.shape and float(np.abs(cur - ref).mean()) < 9
    end = tm
    t = tm
    while t < tm + 5.0 and same(t):
        end = t + 0.1; t += 0.1
    t = tm   # and how long it has been there, so the plate can take over from the word
    it["end"] = max(t1, end)
    ms = masks(max(0, t0 - 0.1), it["end"])
    rest = np.zeros_like(ms[0][1])
    for _, m in ms:
        rest |= m
    a, b2, c, d = int(by0 * scale), int(by1 * scale) + 1, int(bx0 * scale), int(bx1 * scale) + 1
    rest[max(a, 0):b2, max(c, 0):d] = 0
    g = int(round(GAP_720 * W / 720 * scale))
    rest = cv2.dilate(rest, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1)))
    cap.release()
    it["cover_px"] = (pw + 2 * pad, ph + 2 * pad)
    cx, cy = px + pw / 2, py + ph / 2
    req = float(it.get("size", 0.085))
    for sz in [req] + [v for v in (0.035, 0.03, 0.026, 0.022) if v < req]:   # largest word size that fits the pill's slot
        lay = punch_layer(it["text"], W, H, brand, sz, min_wh=it["cover_px"])
        w, h = lay.shape[1], lay.shape[0]
        x, y = cx - w / 2, cy - h / 2
        hit = int(rest[max(int(y * scale), 0):int((y + h) * scale) + 1, max(int(x * scale), 0):int((x + w) * scale) + 1].sum())
        if not hit:
            it["size"] = sz; it["cover_px"] = it["cover_px"]
            break
    if y < BAND[0] * H or y + h > BAND[1] * H or x < 0.06 * W or x + w > 0.94 * W:
        return {"ok": False, "problem": "the plate would leave the content band or the side margins", "pill_px": [round(px), round(py), round(pw), round(ph)]}
    if hit:
        return {"ok": False, "problem": "no legal place: the plate that covers the pill would come within 24 px (at 720 wide) of a card or text",
                "pill_px": [round(px), round(py), round(pw), round(ph)], "plate_px": [round(x), round(y), w, h]}
    it["pos"] = [cx / W, cy / H]
    return {"ok": True, "pill_px": [round(px), round(py), round(pw), round(ph)], "plate_px": [round(x), round(y), w, h], "until": round(it["end"], 2)}


class NoLegalPlace(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(f"{sum(1 for r in report if r.get('failed'))} punch word(s) have no legal place (24 px gap, 20-78% band); nothing was rendered. Move or remove them.")


def run(video, out, items, words=None, check=False, auto_place=False, replace_caption=False):
    """One entry for the CLI and MCP: optional crowding check, then render. check=True returns {"report", "ok"} and renders nothing.
    A punch word with no legal place raises NoLegalPlace (nothing rendered)."""
    words = load_words(words) if isinstance(words, (str, Path)) else words
    if not (check or auto_place or replace_caption):
        return apply(video, out, items, words)
    parsed = parse_items(items, words)
    if replace_caption:
        for it in parsed:
            if it["kind"] == "punch" and not it.get("keep_caption"):
                it["replace"] = True
    rep = crowding(video, parsed, words, auto_place=auto_place)
    if check:
        return {"report": rep, "ok": not any(r.get("failed") for r in rep)}
    if any(r.get("failed") for r in rep):
        raise NoLegalPlace(rep)
    keep = [it for it in parsed if not it.get("dropped")]
    for it in keep:
        it["type"] = it["kind"]
        if it.get("replace"):
            it["until"] = it["end"]
    res = apply(video, out, keep, words)
    res["report"] = rep
    return res
