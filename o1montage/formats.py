"""Export format helper for the editor: which preset matches a source, and a render-time estimate.

Ideas only (match the source shape, show an ETA, tag the best match). Pure functions, no UI and no ffmpeg here,
so the editor, the CLI and agents can all call them.
"""
from __future__ import annotations
import json, statistics, time
from pathlib import Path

LABELS = {
    "tiktok": ("TikTok", "9:16, up to 10 min"), "shorts": ("YouTube Shorts", "9:16, up to 60 s"),
    "reels": ("Instagram Reels", "9:16, up to 90 s"), "square": ("Square", "1:1"),
    "landscape": ("Landscape", "16:9"), "preview": ("Preview", "small 9:16, fast"),
}
STATS_FILE = "render_stats.json"
KEEP = 20


def orientation(w, h):
    r = w / max(h, 1)
    return "landscape" if r >= 1.2 else ("square" if r >= 0.85 else "portrait")


def best_match(w, h, duration=None):
    """Preset that fits the source shape. Portrait stays on tiktok (the default, longest vertical cap)."""
    o = orientation(w, h)
    return {"landscape": "landscape", "square": "square", "portrait": "tiktok"}[o]


def estimate_seconds(history, quality, duration):
    """Median render seconds per output second for this quality, times duration. None without history."""
    rs = [x["ratio"] for x in history if x.get("quality") == quality and x.get("ratio")]
    if not rs or not duration:
        return None, 0
    return round(statistics.median(rs) * duration, 1), len(rs)


def describe(presets, w, h, duration, quality="standard", history=()):
    """presets = engine.PRESETS. Returns the format list for the editor."""
    best = best_match(w, h, duration) if w and h else None
    eta, n = estimate_seconds(history, quality, duration)
    out = []
    for name, (pw, ph, fps, pmax) in presets.items():
        lab, note = LABELS.get(name, (name, ""))
        out.append({"id": name, "label": lab, "note": note, "size": f"{pw}x{ph}", "fps": fps, "max_seconds": pmax,
                    "best": name == best, "too_long": bool(duration and duration > pmax),
                    "eta_seconds": eta, "eta_from": n})
    return {"best": best, "orientation": orientation(w, h) if w and h else None, "formats": out}


def load(work):
    try:
        return json.loads((Path(work) / STATS_FILE).read_text())
    except Exception:
        return []


def record(work, result, quality):
    """Remember how long a finished render took, so the next ETA comes from this computer."""
    try:
        d, s = float(result.get("duration") or 0), float(result.get("render_seconds") or 0)
        if d <= 0 or s <= 0:
            return
        h = load(work)[-(KEEP - 1):] + [{"quality": quality or "standard", "ratio": round(s / d, 3), "at": int(time.time())}]
        (Path(work) / STATS_FILE).write_text(json.dumps(h))
    except Exception:
        pass
