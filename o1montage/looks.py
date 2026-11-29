"""Selectable edit looks: cut pacing, zoom style, transitions. Each has a name you can pass as a CLI flag,
a brand.yaml key (pacing / zoom_style / transitions) or an MCP parameter."""
from __future__ import annotations

# cut pacing: (min_len, max_len, target_low, target_high) in seconds
PACING = {
    "relaxed":  (2.4, 6.0, 3.6, 5.0),
    "balanced": (1.5, 4.4, 2.0, 3.4),
    "fast":     (1.0, 2.8, 1.3, 2.0),
    "hyper":    (0.7, 1.8, 0.8, 1.3),
}
# zoom style: kinds allowed, easing power (higher = softer start and stop), pan amount
ZOOM_STYLES = {
    "gentle":    {"kinds": ["push", "wide", "pull", "drift"], "scale": 0.28, "pan": 0.008},
    "creator":   {"kinds": ["creator", "hold", "creator", "hold", "push"], "scale": 1.0, "pan": 0.0},
    "smooth":    {"kinds": ["push", "drift", "wide", "pull"], "scale": 0.7, "pan": 0.03},
    "punchy":    {"kinds": ["push", "punch", "pull", "wide", "tight", "drift"], "scale": 1.0, "pan": 0.05},
    "cinematic": {"kinds": ["wide", "drift"], "scale": 0.55, "pan": 0.02},
    "dynamic":   {"kinds": ["push", "punch", "pull", "tight", "drift"], "scale": 1.25, "pan": 0.07},
    "contextual": {"kinds": ["flat"], "scale": 0.0, "pan": 0.0},   # no camera moves; a small punch-in only on emphasis and energy peaks
    "none":      {"kinds": ["flat"], "scale": 0.0, "pan": 0.0},
}
# transitions: effect cycle applied at shot starts (the sequence repeats)
TRANSITIONS = {
    "pro":       ("none", "none", "none", "settle"),
    "mixed":     ("none", "whip", "none", "flash"),
    "smooth":    ("settle", "blur", "settle", "blur"),
    "energetic": ("whip", "glitch", "flash", "whip"),
    "clean":     ("settle",),
    "cut":       ("none",),
}

# output quality: (resolution scale, crf, x264 preset)
QUALITY = {
    "draft":    (0.5, 28, "ultrafast"),
    "standard": (1.0, 20, "veryfast"),
    "high":     (1.0, 15, "slow"),
}


# one-name bundles: a whole look from one flag (reel --look neon-creator). Explicit flags still win.
LOOKS = {
    "pro-clean":    {"desc": "Calm, professional: no zoom, hard cuts, clean captions.", "style": "podcast", "pacing": "balanced", "zoom_style": "none", "transitions": "pro"},
    "neon-creator": {"desc": "Style study of Arabic creator reels: ~2.5 s shots, no zoom by default (zoom is opt-in), hard cuts, glowing neon captions, -14 LUFS.",
                     "style": "neon", "pacing": "fast", "zoom_style": "none", "transitions": "cut"},
}


def apply_quality(quality, W, H, brand=None):
    q = quality or (brand or {}).get("quality") or "standard"
    check("quality", q, QUALITY)
    sc, crf, x264 = QUALITY[q]
    W2, H2 = int(W * sc) // 2 * 2, int(H * sc) // 2 * 2
    return q, W2, H2, crf, x264


def check(kind, name, table):
    if name not in table:
        raise ValueError(f"unknown {kind} '{name}'. choose: {', '.join(table)}")
    return name


def describe():
    return {"quality": list(QUALITY), "pacing": list(PACING), "zoom_style": list(ZOOM_STYLES), "transitions": list(TRANSITIONS)}
