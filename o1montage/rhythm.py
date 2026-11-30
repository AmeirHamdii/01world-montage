"""Cut-rhythm helper: propose cut points on phrase starts from word timings, and warn about shots that run too long."""
from __future__ import annotations
import re, subprocess
from .common import ffmpeg


def phrase_starts(words, gap=0.20):
    """Start times of words that open a phrase: the first word, a word after a pause longer than gap, or after . ! ? ، punctuation."""
    out = [(words[0]["start"], 0)]
    for i in range(1, len(words)):
        a, b = words[i - 1], words[i]
        if b["start"] - a["end"] > gap or a["w"][-1:] in ".!?؟،,":
            out.append((b["start"], i))
    return out


def propose(words, total=None, hook_s=6.0, hook_every=1.5, body_every=3.0, max_shot=4.0, min_shot=0.9, snap=0.6):
    """A cut every `hook_every` s for the first `hook_s` s, then every `body_every` s, snapped to the nearest phrase start
    (a word start, flagged mid_phrase, when no phrase start is within `snap` s of the target). No shot is allowed to pass `max_shot`."""
    if not words:
        raise ValueError("no words")
    if min_shot <= 0 or max_shot < min_shot:
        raise ValueError("max_shot must be at least min_shot, and min_shot above 0")
    total = total or words[-1]["end"] + 0.3
    ps = phrase_starts(words)
    cuts, t = [{"t": 0.0, "word": words[0]["w"], "mid_phrase": False}], 0.0
    while True:
        every = hook_every if t < hook_s else body_every
        lo, hi, target = t + min_shot, t + max_shot, t + every
        if target >= total - min_shot:
            break
        cand = [(abs(s - target), s, i, False) for s, i in ps if lo <= s <= hi and abs(s - target) <= snap]
        if not cand:
            cand = [(abs(w["start"] - target), w["start"], i, True) for i, w in enumerate(words) if lo <= w["start"] <= hi]
        if cand:
            _, s, i, mid = min(cand)
            cuts.append({"t": round(s, 3), "word": words[i]["w"], "mid_phrase": mid}); t = s
        else:   # silence or gap longer than max_shot: cut on the clock
            t = round(target, 3); cuts.append({"t": t, "word": None, "mid_phrase": True})
    return cuts


def detect_cuts(video, threshold=0.3):
    r = subprocess.run([ffmpeg(), "-v", "info", "-i", str(video), "-vf", f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [0.0] + [round(float(x), 3) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def check(cuts, total, words=None, max_shot=4.0, near=0.25):
    """Warnings for an existing cut list (seconds): shots over max_shot, and cuts far from any phrase start."""
    pts = sorted(set([0.0] + [float(c) for c in cuts] + [float(total)]))
    warns = []
    for a, b in zip(pts, pts[1:]):
        if b - a > max_shot:
            warns.append({"kind": "long_shot", "start": round(a, 2), "end": round(b, 2), "len": round(b - a, 2), "max": max_shot})
    if words:
        starts = [s for s, _ in phrase_starts(words)]
        for c in pts[1:-1]:
            if min(abs(c - s) for s in starts) > near:
                warns.append({"kind": "off_phrase", "t": round(c, 2), "note": f"cut is more than {near}s from a phrase start"})
    return warns


def detect_changes(video, step=0.1, thr=1.0, min_gap=0.5):
    """Times where something new appears on screen without a hard cut (an element enters, a card swaps): the mean frame difference
    over `step` seconds jumps above `thr` (grey levels at 1/8 size). For reels built from animated elements instead of cuts."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    prev, out, n, last = None, [0.0], 0, -9.0
    k = max(1, int(round(step * fps)))
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if n % k == 0:
            g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA).astype(np.float32)
            if prev is not None:
                d = float(np.abs(g - prev).mean())
                if d > thr and n / fps - last >= min_gap:
                    out.append(round(n / fps, 2)); last = n / fps
            prev = g
        n += 1
    cap.release()
    return out
