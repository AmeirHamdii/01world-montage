"""Caption placement: move, motion presets and depth ("behind the subject") for ANY caption style.

The style draws as usual onto a black and a white copy of the frame; the two renders give an exact
RGBA layer. That layer is then moved, animated and composited, optionally under the person matte.
Everything is optional: with no option set the style draws exactly as before.
"""
from __future__ import annotations
import math
import numpy as np
import cv2

MOTIONS = ["none", "slide", "pop", "rise", "drift"]
TILT_MOTIONS = ["none", "in", "wobble", "settle"]
# preset name -> defaults for tilt (deg), skew, persp (3D), tilt_motion, motion. Explicit options win.
PRESETS = {
    "none": {},
    "comic": dict(tilt=-4.0, tilt_motion="wobble", motion="pop"),
    "swing": dict(tilt=-3.0, tilt_motion="settle"),
    "slant": dict(skew=0.22),
    "tilt3d": dict(persp=0.5, tilt=-3.0, tilt_motion="in"),
    "poster": dict(tilt=-6.0, skew=0.12, tilt_motion="in", motion="rise"),
}


def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


class CaptionPlacer:
    def __init__(self, cap, W, H, x=None, y=None, positions=None, motion="none", motion_dur=0.25,
                 behind=False, matte=None, guides=False,
                 tilt=None, skew=None, persp=None, tilt_motion=None, tilts=None, preset="none", anim="none", anim_dur=0.3):
        from . import textlib
        if anim not in ("none", None) and anim not in textlib.ANIMS:
            raise ValueError(f"unknown caption animation '{anim}'. Choose from: {', '.join(textlib.ANIMS)}")
        self.anim = None if anim in (None, "none") else anim
        self.anim_dur = max(0.05, float(anim_dur))
        if preset not in PRESETS:
            raise ValueError(f"unknown caption preset '{preset}'. Choose from: {', '.join(PRESETS)}")
        pr = PRESETS[preset]
        tilt = pr.get("tilt", 0.0) if tilt is None else tilt
        skew = pr.get("skew", 0.0) if skew is None else skew
        persp = pr.get("persp", 0.0) if persp is None else persp
        tilt_motion = pr.get("tilt_motion", "none") if tilt_motion is None else tilt_motion
        if motion == "none":
            motion = pr.get("motion", "none")
        if tilt_motion not in TILT_MOTIONS:
            raise ValueError(f"unknown tilt motion '{tilt_motion}'. Choose from: {', '.join(TILT_MOTIONS)}")
        self.tilt, self.skew, self.persp, self.tilt_motion = float(tilt), float(skew), float(persp), tilt_motion
        self.tilts = {int(k): float(v) for k, v in (tilts or {}).items()}
        self.cap, self.W, self.H = cap, W, H
        self.x, self.y = x, y
        self.positions = {int(k): tuple(v) for k, v in (positions or {}).items()}
        self.motion, self.motion_dur = motion, max(0.05, float(motion_dur))
        self.behind, self.matte, self.guides = behind, matte, guides
        self.active = any([x is not None, y is not None, self.positions, motion != "none", behind, self.tilt, self.skew, self.persp, self.tilts, tilt_motion != "none", self.anim])
        if motion not in MOTIONS:
            raise ValueError(f"unknown caption motion '{motion}'. Choose from: {', '.join(MOTIONS)}")

    def pre(self, frame, t):
        self.cap.pre(frame, t)

    def draw(self, frame, t):
        if not self.active or self.cap.name == "behind":
            self.cap.draw(frame, t)
        else:
            ci, _ = self.cap.locate(t)
            if ci is not None:
                self._draw_layer(frame, t, ci)
        if self.guides:
            self._guides(frame)

    def _layer(self, t):
        blk = np.zeros((self.H, self.W, 3), np.uint8)
        wht = np.full((self.H, self.W, 3), 255, np.uint8)
        self.cap.draw(blk, t)
        self.cap.draw(wht, t)
        d = (wht.astype(np.float32) - blk.astype(np.float32)).mean(2)
        a = np.clip(1 - d / 255.0, 0, 1)
        rgb = np.where(a[..., None] > 0.01, blk / np.maximum(a[..., None], 0.01), 0)
        return np.clip(rgb, 0, 255), a

    def _draw_layer(self, frame, t, ci):
        rgb, a = self._layer(t)
        ys, xs = np.nonzero(a > 0.05)
        if len(xs) == 0:
            return
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        px, py = self.positions.get(ci, (self.x, self.y))
        tx = cx if px is None else px * self.W
        ty = cy if py is None else py * self.H
        dx, dy, sc, op = tx - cx, ty - cy, 1.0, 1.0
        t0 = self.cap.ranges[ci][0]
        p = _ease((t - t0) / self.motion_dur)
        if self.motion == "slide":
            dx += (1 - p) * -0.45 * self.W; op = p
        elif self.motion == "rise":
            dy += (1 - p) * 0.07 * self.H; op = p
        elif self.motion == "pop":
            sc = 1 + (1 - p) * 0.35; op = min(1.0, p * 2.5)
        elif self.motion == "drift":
            dy += -0.012 * self.H * (t - t0) + math.sin((t - t0) * 2.2) * 0.004 * self.H
            dx += math.sin((t - t0) * 1.7) * 0.006 * self.W; op = min(1.0, p * 2)
        ex = {}
        if self.anim:
            from . import textlib
            m = 70
            ya, yb, xa, xb = max(ys.min() - m, 0), min(ys.max() + m, self.H), max(xs.min() - m, 0), min(xs.max() + m, self.W)
            ra, rb = self.cap.ranges[ci]
            _, act = self.cap.locate(t)
            ch = self.cap.chunks[ci]
            c = textlib.Ctx(self.cap.rtl, t - t0, self.anim_dur, min(max((t - ra) / max(rb - ra, 1e-3), 0), 1), len(ch),
                            ch.index(act) if act in ch else 0, getattr(self.cap, "anim_fill", self.cap.col["coral"]), self.W, self.H)
            r2, a2, ex = textlib.ANIMS[self.anim][0](rgb[ya:yb, xa:xb].copy(), a[ya:yb, xa:xb].copy(), c)
            rgb = rgb.copy(); a = a.copy()
            rgb[ya:yb, xa:xb] = r2; a[ya:yb, xa:xb] = a2
            dx += ex.get("dx", 0.0); dy += ex.get("dy", 0.0); op *= ex.get("op", 1.0)
        ang = self.tilts.get(ci, self.tilt) + ex.get("ang", 0.0)
        q = t - t0
        if self.tilt_motion == "in":
            ang += (1 - p) * 14.0
        elif self.tilt_motion == "wobble":
            ang += 3.0 * math.sin(q * 7.0) * math.exp(-q * 1.2) + 1.2 * math.sin(q * 2.3)
        elif self.tilt_motion == "settle":
            ang += 12.0 * math.exp(-q * 7.0) * math.cos(q * 16.0)
        r = math.radians(ang)
        sx_, sy_ = sc * ex.get("sx", 1.0), sc * ex.get("sy", 1.0)
        A = np.array([[sx_ * math.cos(r), -sy_ * math.sin(r) + self.skew * sy_, 0],
                      [sx_ * math.sin(r), sy_ * math.cos(r), 0],
                      [self.persp * 0.5 / self.W, 0, 1]], np.float64)
        Tc = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], np.float64)
        Tt = np.array([[1, 0, cx + dx], [0, 1, cy + dy], [0, 0, 1]], np.float64)
        M = Tt @ A @ Tc
        rgb = cv2.warpPerspective(rgb, M, (self.W, self.H), flags=cv2.INTER_LINEAR)
        a = cv2.warpPerspective(a, M, (self.W, self.H), flags=cv2.INTER_LINEAR) * op
        if self.behind and self.matte is not None:
            m = self.matte.mask(frame, t)
            a = a * (1 - m)
        a3 = a[..., None]
        frame[:] = np.clip(frame * (1 - a3) + rgb * a3, 0, 255).astype(np.uint8)

    def _guides(self, frame):
        H, W = self.H, self.W
        c = (255, 255, 255)
        ov = frame.copy()
        cv2.rectangle(ov, (int(W * .06), int(H * .08)), (int(W * .94), int(H * .78)), c, 2)
        cv2.line(ov, (W // 2, 0), (W // 2, H), c, 1)
        cv2.line(ov, (0, H // 2), (W, H // 2), c, 1)
        frame[:] = cv2.addWeighted(ov, 0.5, frame, 0.5, 0)
