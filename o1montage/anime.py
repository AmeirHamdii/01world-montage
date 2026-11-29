"""Anime look and live-action to anime morph (free, CPU only, OpenCV). Optional, off by default.

animefy(): smooth flat colour regions, posterise, dark outlines, neon/sunset palette, glow.
AnimeFx: whole-clip look (strength) and/or a morph: a wavy ink wipe from live to anime with speed lines and shock-ring swishes,
the way anime cuts do it. Ideas from studying a reference reel (plane morph); no code or assets from it."""
from __future__ import annotations
import re
import numpy as np
import cv2

PALETTES = {
    # shadow, mid, light (RGB) for the gradient map
    "neon": ((18, 10, 52), (150, 60, 190), (255, 150, 215)),
    "sunset": ((30, 12, 60), (190, 70, 120), (255, 190, 140)),
    "natural": None,
    "night": ((6, 5, 28), (40, 28, 105), (130, 90, 200)),
}


def _gradmap(luma, pal):
    s, m, l = [np.array(c, np.float32) for c in pal]
    x = luma[..., None]
    lo = s + (m - s) * np.clip(x * 2, 0, 1)
    hi = m + (l - m) * np.clip(x * 2 - 1, 0, 1)
    return np.where(x < 0.5, lo, hi)


def animefy(frame, palette="neon", levels=7, outline=1.0, glow=0.35, sat=1.35, pal_mix=0.55, subject=None):
    """subject: optional (h,w) 0..1 person mask. The person keeps the palette, the background goes to a dark night palette."""
    h, w = frame.shape[:2]
    s = 0.5 if max(h, w) > 900 else 1.0
    small = cv2.resize(frame, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1 else frame
    sm = small
    for _ in range(2):
        sm = cv2.bilateralFilter(sm, 7, 40, 7)
    q = (np.floor(sm.astype(np.float32) / 255.0 * levels) + 0.5) / levels
    q = np.clip(q, 0, 1)
    hsv = cv2.cvtColor((q * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255)
    col = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    pal = PALETTES.get(palette)
    if pal:
        luma = (0.299 * col[..., 0] + 0.587 * col[..., 1] + 0.114 * col[..., 2]) / 255.0
        fg = col * (1 - pal_mix) + _gradmap(luma, pal) * pal_mix
        if subject is not None:
            sm_ = cv2.resize(subject.astype(np.float32), (col.shape[1], col.shape[0]), interpolation=cv2.INTER_AREA)
            sm_ = cv2.GaussianBlur(sm_, (0, 0), 2)[..., None]
            bg = (col * 0.25 + _gradmap(luma, PALETTES["night"]) * 0.75) * 0.8
            col = fg * sm_ + bg * (1 - sm_)
        else:
            col = fg
    if outline > 0:
        g = cv2.cvtColor(sm, cv2.COLOR_RGB2GRAY)
        e = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 55, 140)
        e = cv2.dilate(e, np.ones((2, 2), np.uint8))
        ink = np.array((24, 14, 48), np.float32)
        a = (e.astype(np.float32) / 255.0 * outline)[..., None]
        col = col * (1 - a) + ink * a
    if glow > 0:
        b = np.clip(col - 150, 0, 255)
        b = cv2.GaussianBlur(b, (0, 0), max(3, 0.02 * max(col.shape[:2])))
        col = col + b * glow * 2.2
    out = np.clip(col, 0, 255).astype(np.uint8)
    if s != 1:
        out = cv2.resize(out, (w, h), interpolation=cv2.INTER_CUBIC)
    return out


def parse_morph(spec):
    """'START[:DUR]' seconds -> (start, dur). Example '2.0:1.1'."""
    if spec in (None, "", "none"):
        return None
    m = re.fullmatch(r"\s*([\d.]+)(?::([\d.]+))?\s*", str(spec))
    if not m:
        raise ValueError(f"bad anime morph '{spec}'. Use START or START:DURATION in seconds, e.g. 2.0:1.1")
    d = float(m.group(2) or 1.1)
    if d < 0.2 or d > 5:
        raise ValueError("morph duration must be between 0.2 and 5 seconds")
    return float(m.group(1)), d


class AnimeFx:
    def __init__(self, strength=0.0, morph=None, palette="neon", matte=None):
        if palette not in PALETTES:
            raise ValueError(f"unknown anime palette '{palette}'. Choose from: {', '.join(PALETTES)}")
        self.k, self.morph, self.pal = float(strength), parse_morph(morph), palette
        if not 0 <= self.k <= 1:
            raise ValueError("anime look strength must be 0 to 1")
        self.matte = matte
        self._grid = None

    def _a(self, frame, t):
        sub = None
        if self.matte is not None:
            try:
                sub = self.matte.mask(frame, t)
            except Exception:
                sub = None
        return animefy(frame, self.pal, subject=sub)

    @property
    def active(self):
        return self.k > 0 or self.morph is not None

    def _xy(self, h, w):
        if self._grid is None or self._grid[0] != (h, w):
            self._grid = ((h, w), np.linspace(0, 1, w, dtype=np.float32)[None, :], np.linspace(0, 1, h, dtype=np.float32)[:, None])
        return self._grid[1], self._grid[2]

    def __call__(self, frame, t):
        h, w = frame.shape[:2]
        if self.morph:
            st, dur = self.morph
            if t < st:
                return frame if self.k <= 0 else self._mix(frame, self.k, t)
            p = min(1.0, (t - st) / dur)
            if p >= 1.0:
                return self._a(frame, t)
            a = self._a(frame, t)
            xx, yy = self._xy(h, w)
            front = p * 1.45 - 0.22
            edge = front + 0.045 * np.sin(yy * 13 + p * 7) + 0.03 * np.sin(yy * 41 + p * 11)
            m = np.clip((edge - xx) / 0.05 + 0.5, 0, 1)[..., None]
            amp = np.sin(np.pi * p) ** 0.7
            live = frame
            kx = int(w * 0.035 * amp) | 1
            if kx > 3:                                     # smear the live side just ahead of the wipe, like a drawn impact frame
                live = cv2.blur(frame, (kx, 1))
            out = (a.astype(np.float32) * m + live.astype(np.float32) * (1 - m))
            out = np.clip(out, 0, 255).astype(np.uint8)
            return self._streaks(out, p, front, t)
        return self._mix(frame, self.k, t) if self.k > 0 else frame

    def _mix(self, frame, k, t=0):
        a = self._a(frame, t)
        return frame if k <= 0 else np.clip(frame.astype(np.float32) * (1 - k) + a.astype(np.float32) * k, 0, 255).astype(np.uint8)

    def _streaks(self, img, p, front, t):
        h, w = img.shape[:2]
        rng = np.random.default_rng(int(t * 12))            # change on twos, like hand-drawn
        amp = np.sin(np.pi * min(1, max(0, p))) ** 0.7
        ov = np.zeros((h, w), np.uint8)
        fx = int(front * w)
        cy = 0.47 * h
        for _ in range(int(16 * amp) + 2):
            y = cy + rng.normal(0, 0.13) * h
            L = rng.uniform(0.12, 0.5) * w
            x0 = fx + rng.uniform(-0.5, 0.12) * w
            th = rng.uniform(max(3, h / 300), max(6, h / 60))
            bend = rng.uniform(-0.012, 0.012) * h
            pts = np.array([(x0, y), (x0 + L * 0.3, y - th / 2 + bend * 0.3), (x0 + L, y + bend),
                            (x0 + L * 0.3, y + th / 2 + bend * 0.3)], np.int32)   # pointed at both ends
            cv2.fillConvexPoly(ov, pts, 255, cv2.LINE_AA)
        for k in range(3):                                   # crescent swishes at the wipe edge
            r = (0.09 + 0.06 * k + 0.14 * p) * h
            cx = fx - (0.03 + 0.045 * k) * w
            for ang in range(-70, 70, 7):
                th = max(1, int((1 - abs(ang) / 80) * h / 110 * (1.2 - 0.25 * k)))
                a0 = np.deg2rad(ang)
                a1 = np.deg2rad(ang + 8)
                p0 = (int(cx + r * 0.55 * np.cos(a0)), int(cy + r * np.sin(a0)))
                p1 = (int(cx + r * 0.55 * np.cos(a1)), int(cy + r * np.sin(a1)))
                cv2.line(ov, p0, p1, 255, th, cv2.LINE_AA)
        a = (cv2.GaussianBlur(ov, (0, 0), 0.8).astype(np.float32) / 255.0 * 0.95 * min(1, amp * 1.6 + 0.1))[..., None]
        tint = np.array((255, 235, 250), np.float32)
        return np.clip(img.astype(np.float32) * (1 - a) + tint * a, 0, 255).astype(np.uint8)
