"""Video/image sources that render a zoomed, panned, cover-fitted view at any time."""
from __future__ import annotations
import numpy as np
import cv2
from pathlib import Path


def render_view(orig: np.ndarray, W: int, H: int, z=1.0, fx=0.5, fy=0.5, rot=0.0):
    """Cover-fit `orig` into WxH, zoom by z about focus (fx, fy in 0..1 of the source), return RGB."""
    sh, sw = orig.shape[:2]
    c = max(W / sw, H / sh)
    if c < 0.55:  # big source: pre-shrink once for quality
        f = max(c * 1.3, 0.01)
        orig = cv2.resize(orig, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        sh, sw = orig.shape[:2]
        c = max(W / sw, H / sh)
    s = c * z
    vw, vh = W / s, H / s
    cx = min(max(fx * sw, vw / 2), sw - vw / 2) if sw > vw else sw / 2
    cy = min(max(fy * sh, vh / 2), sh - vh / 2) if sh > vh else sh / 2
    M = np.float32([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]])
    if rot:
        R = cv2.getRotationMatrix2D((W / 2, H / 2), rot, 1.0)
        M = (np.vstack([R, [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2].astype(np.float32)
    out = cv2.warpAffine(orig, M, (W, H), flags=cv2.INTER_CUBIC if s >= 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
    return sharpen(out) if s > 1.15 else out


def pick_layout(sw, sh, W, H, mode="auto"):
    """fill = crop to fill the frame (needs a big source), fit = whole frame sharp on a blurred backdrop.
    auto: fill only when the crop needs less than 1.3x upscaling; otherwise fit (a 720p clip stretched to 1080x1920 is a 2.7x upscale and looks soft)."""
    if mode in ("fill", "fit"):
        return mode
    return "fill" if max(W / sw, H / sh) <= 1.3 else "fit"


def render_fit(orig, W, H, z=1.0, fx=0.5, fy=0.5, cy=0.43):
    """Whole source frame at full output width (sharp, only downscaled), over a soft darkened copy of itself."""
    sh, sw = orig.shape[:2]
    base = cv2.resize(orig, (W, max(2, int(round(sh * W / sw)))), interpolation=cv2.INTER_AREA if W < sw else cv2.INTER_CUBIC)
    bh, bw = base.shape[:2]
    c = max(W / bw, H / bh)
    small = cv2.resize(base, (max(8, int(bw * c / 10)), max(8, int(bh * c / 10))), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 3)
    bg = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    bg = (bg.astype(np.float32) * 0.5).astype(np.uint8)
    z = max(z, 1.0)
    x0 = W / 2 - min(max(fx, 0.0), 1.0) * bw * z if z > 1 else (W - bw) / 2
    if z > 1:
        x0 = min(0, max(W - bw * z, x0))
    y0 = cy * H - bh * z / 2
    M = np.float32([[z, 0, x0], [0, z, y0]])
    fgmask = np.zeros((H, W), np.uint8)
    cv2.rectangle(fgmask, (int(np.ceil(x0)), int(np.ceil(y0))), (int(np.floor(x0 + bw * z)) - 1, int(np.floor(y0 + bh * z)) - 1), 255, -1)
    fg = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_CUBIC if z > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    m = (fgmask > 0)[..., None]
    return np.where(m, fg, bg)


def sharpen(img, amount=0.35):
    b = cv2.GaussianBlur(img, (0, 0), 1.1)
    return cv2.addWeighted(img, 1 + amount, b, -amount, 0)


class FootageSource:
    """Sequential-friendly reader. get(t) returns the original RGB frame nearest time t (seconds)."""

    def __init__(self, path):
        self.path = str(path)
        self.cap = cv2.VideoCapture(self.path)
        if not self.cap.isOpened():
            raise RuntimeError(f"cannot open video: {path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.duration = self.n / self.fps if self.n else 0
        self.idx = -1
        self.last = None

    def get(self, t):
        i = max(0, int(round(t * self.fps)))
        if self.n:
            i = min(i, self.n - 1)
        if i == self.idx and self.last is not None:
            return self.last
        if i < self.idx or i - self.idx > 45:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            self.idx = i - 1
        while self.idx < i:
            ok = self.cap.grab()
            self.idx += 1
            if not ok:
                break
        ok, fr = self.cap.retrieve()
        if ok:
            self.last = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        return self.last

    def close(self):
        self.cap.release()


def face_track(src: FootageSource, t0: float, t1: float, step=0.5):
    """Return (times, fx, fy) of the largest face, smoothed. Falls back to centre."""
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    ts = np.arange(t0, max(t1, t0 + step), step)
    fxs, fys = [], []
    last = (0.5, 0.42)
    for t in ts:
        fr = src.get(t)
        if fr is None:
            fxs.append(last[0]); fys.append(last[1]); continue
        g = cv2.cvtColor(cv2.resize(fr, None, fx=320 / fr.shape[1], fy=320 / fr.shape[1]), cv2.COLOR_RGB2GRAY)
        faces = cas.detectMultiScale(g, 1.2, 5, minSize=(24, 24))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            last = ((x + w / 2) / g.shape[1], (y + h * 0.9) / g.shape[0])
        fxs.append(last[0]); fys.append(last[1])
    k = 3
    sm = lambda a: np.convolve(np.pad(a, (k, k), mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    return ts, sm(np.array(fxs)), sm(np.array(fys))


class ImageSource:
    """A still image with Ken Burns motion."""

    def __init__(self, path):
        im = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if im is None:
            raise RuntimeError(f"cannot read image: {path}")
        self.img = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
        self.duration = 1e9

    def get(self, t):
        return self.img


def apply_color_grade(frame, contrast=1.06, saturation=1.08, warmth=0.0, vignette=0.0):
    f = frame.astype(np.float32)
    f = (f - 128) * contrast + 128
    if saturation != 1.0:
        gray = f.mean(axis=2, keepdims=True)
        f = gray + (f - gray) * saturation
    if warmth:
        f[..., 0] += 6 * warmth
        f[..., 2] -= 6 * warmth
    return np.clip(f, 0, 255).astype(np.uint8)
