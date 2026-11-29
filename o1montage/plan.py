"""Edit planning: shots snapped to the beat grid, zoom variety, emphasis words."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .audio import snap
from .textfx import parse_number
from . import looks

ZOOMS = {
    "push": (1.0, 1.15),
    "punch": (1.26, 1.26),
    "pull": (1.30, 1.0),
    "wide": (1.0, 1.06),
    "tight": (1.45, 1.45),
    "drift": (1.12, 1.22),
    "flat": (1.0, 1.0),
    "creator": (1.0, 1.32),
    "hold": (1.0, 1.0),
}


@dataclass
class Shot:
    start: float
    end: float
    kind: str
    z0: float
    z1: float
    pan: float          # small horizontal focus offset (-0.06..0.06)
    effect: str = "none"
    forced: bool = False  # starts at a jump cut (silence removed)


def phrase_breaks(words, gap=0.20):
    br = []
    for i, w in enumerate(words[:-1]):
        g = words[i + 1]["start"] - w["end"]
        if g > gap or w["w"][-1:] in ".!?؟،,":
            br.append((w["end"] + words[i + 1]["start"]) / 2)
    return br


def emphasis_times(words, extra=()):
    ex = {e for e in extra}
    out = []
    for w in words:
        if parse_number(w["w"]) is not None or w["w"].strip(".,!؟?،") in ex:
            out.append(w["start"])
    return out


def energy_peaks(words, voice, sr, ratio=1.6, min_gap=3.0):
    """Start times of words spoken clearly louder than the speaker's norm (energy shifts), at most one per `min_gap` seconds.
    Used by zoom_style contextual: zoom only where the delivery itself lifts."""
    mono = np.abs(np.asarray(voice, dtype=np.float32))
    mono = mono.mean(axis=1) if mono.ndim > 1 else mono
    vals = []
    for w in words:
        a, b = int(w["start"] * sr), int(max(w["end"], w["start"] + 0.05) * sr)
        seg = mono[a:b]
        vals.append(float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0)
    if len(vals) < 8:
        return []
    med = float(np.median([v for v in vals if v > 0]) or 1e-6)
    out, last = [], -1e9
    for w, v in zip(words, vals):
        if v > med * ratio and w["start"] - last >= min_gap and len(w["w"].strip(".,!؟?،")) > 2:
            out.append(w["start"]); last = w["start"]
    return out


def plan_shots(words, total, beats=None, forced=(), seed=3, min_len=None, max_len=None, effects=None,
               style="hormozi", pacing="balanced", zoom_style="punchy", transitions="mixed"):
    looks.check("pacing", pacing, looks.PACING); looks.check("zoom_style", zoom_style, looks.ZOOM_STYLES)
    looks.check("transitions", transitions, looks.TRANSITIONS)
    pmin, pmax, tlo, thi = looks.PACING[pacing]
    min_len = min_len or pmin; max_len = max_len or pmax
    effects = looks.TRANSITIONS[transitions] if effects is None else effects
    zs = looks.ZOOM_STYLES[zoom_style]
    rng = np.random.default_rng(seed)
    forced = sorted(f for f in forced if 0.8 < f < total - 0.8)
    cands = sorted(snap(b, beats) for b in phrase_breaks(words))
    bounds = [0.0]
    pos = 0.0
    kinds = list(zs["kinds"])
    while pos < total - min_len:
        target = pos + float(rng.uniform(tlo, thi))
        nxt = None
        f = [x for x in forced if pos + 0.9 < x <= pos + max_len]
        if f and f[0] <= target + 0.6:
            nxt = f[0]
        if nxt is None:
            c = [x for x in cands if pos + min_len <= x <= pos + max_len]
            if c:
                nxt = min(c, key=lambda x: abs(x - target))
        if nxt is None:
            nxt = snap(min(target, total), beats, 0.4)
        nxt = max(nxt, pos + 1.0)
        if total - nxt < min_len * 0.7:
            break
        bounds.append(nxt)
        pos = nxt
    bounds.append(total)
    shots, prev, ei = [], "", 0
    for a, b in zip(bounds[:-1], bounds[1:]):
        choices = [k for k in kinds if k != prev and not (prev in ("punch", "tight") and k in ("punch", "tight"))] or kinds
        k = choices[int(rng.integers(0, len(choices)))] if a > 0 else kinds[0]
        z0, z1 = ZOOMS[k]
        sc = zs["scale"]
        z0, z1 = 1 + (z0 - 1) * sc, 1 + (z1 - 1) * sc
        is_forced = any(abs(a - f) < 0.02 for f in forced)
        eff = "none"
        if a > 0 and not is_forced and effects:
            eff = effects[ei % len(effects)]
            ei += 1
        shots.append(Shot(a, b, k, z0, z1, float(rng.uniform(-zs["pan"], zs["pan"])), eff, is_forced))
        prev = k
    return shots


def shot_at(shots, t):
    lo, hi = 0, len(shots) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if shots[mid].end <= t:
            lo = mid + 1
        else:
            hi = mid
    return shots[lo]


def zoom_at(shot: Shot, t):
    p = (t - shot.start) / max(shot.end - shot.start, 1e-6)
    p = min(max(p, 0), 1)
    p = p * p * p * (p * (6 * p - 15) + 10)  # smootherstep: no jerk at cut points
    return shot.z0 + (shot.z1 - shot.z0) * p


def apply_overrides(shots, overrides):
    """overrides: {shot_index: {"zoom": kind or "none", "effect": none|whip|flash|glitch|settle|blur}} from the editor."""
    for k, o in (overrides or {}).items():
        i = int(k)
        if not 0 <= i < len(shots):
            continue
        sh = shots[i]
        z = o.get("zoom")
        if z:
            z = "flat" if z == "none" else z
            if z not in ZOOMS:
                raise ValueError(f"unknown zoom '{z}'")
            sh.kind = z
            sh.z0, sh.z1 = ZOOMS[z]
        if o.get("effect") and not sh.forced:
            sh.effect = o["effect"]
    return shots
