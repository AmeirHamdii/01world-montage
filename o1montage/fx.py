"""Transitions and per-frame effects."""
from __future__ import annotations
import numpy as np
import cv2
from .common import ease_in_out, ease_out_cubic

TRANSITIONS = ["crossfade", "slide", "zoom", "wipe", "glitch", "flash", "whip"]


def transition(a: np.ndarray, b: np.ndarray, p: float, kind="crossfade"):
    """Blend frame a into b, p in 0..1."""
    p = float(min(max(p, 0), 1))
    H, W = a.shape[:2]
    if kind == "crossfade":
        return cv2.addWeighted(a, 1 - p, b, p, 0)
    e = ease_in_out(p)
    if kind == "slide":
        off = int(W * e)
        out = np.empty_like(a)
        out[:, :W - off] = a[:, off:]
        out[:, W - off:] = b[:, :off]
        return out
    if kind == "wipe":
        x = int(W * e)
        out = a.copy()
        out[:, :x] = b[:, :x]
        out[:, max(x - 6, 0):x + 6] = (230, 230, 230)
        return out
    if kind == "zoom":
        z = 1 + 0.5 * e
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        az = cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        bz = cv2.warpAffine(b, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.5 - 0.5 * e), (W, H), borderMode=cv2.BORDER_REFLECT)
        return cv2.addWeighted(az, 1 - e, bz, e, 0)
    if kind == "flash":
        base = a if p < 0.5 else b
        k = 1 - abs(p - 0.5) * 2
        return cv2.addWeighted(base, 1 - k * 0.85, np.full_like(base, 255), k * 0.85, 0)
    if kind == "whip":
        base = a if p < 0.5 else b
        k = 1 - abs(p - 0.5) * 2
        return whip(base, k)
    if kind == "glitch":
        base = a if p < 0.5 else b
        return glitch(base, 1 - abs(p - 0.5) * 2)
    return b if p > 0.5 else a


def whip(frame, k, direction=1):
    """Horizontal motion blur whose strength k is 0..1."""
    k = k * k * (3 - 2 * k)
    n = int(3 + 60 * k) | 1
    if n < 5:
        return frame
    ker = np.zeros((1, n), np.float32)
    ker[0, :] = 1.0 / n
    return cv2.filter2D(frame, -1, ker)


def glitch(frame, k, seed=0):
    if k <= 0.02:
        return frame
    rng = np.random.default_rng(int(k * 1000) + seed)
    out = frame.copy()
    H, W = out.shape[:2]
    sh = int(W * 0.04 * k) + 1
    out[..., 0] = np.roll(out[..., 0], sh, axis=1)
    out[..., 2] = np.roll(out[..., 2], -sh, axis=1)
    for _ in range(int(3 + 8 * k)):
        y = int(rng.integers(0, H - 20))
        h = int(rng.integers(6, 40))
        out[y:y + h] = np.roll(out[y:y + h], int(rng.integers(-60, 60) * k), axis=1)
    return out


def flash(frame, k):
    k = float(min(max(k, 0), 1))
    return cv2.addWeighted(frame, 1 - k * 0.8, np.full_like(frame, 255), k * 0.8, 0)


def vignette_apply(frame, v):
    return (frame.astype(np.float32) * v).astype(np.uint8)


def softblur(frame, k):
    """Cheap gaussian-like blur (down and up scale), k 0..1. Used for the 'blur' transition."""
    k = float(min(max(k, 0), 1))
    if k < 0.04:
        return frame
    H, W = frame.shape[:2]
    f = 1 + 7 * k
    small = cv2.resize(frame, (max(int(W / f), 8), max(int(H / f), 8)), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC)
