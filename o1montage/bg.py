"""Background tools: remove or replace the background behind the speaker (free person matte). Optional.

Modes: none | remove (solid colour) | color | gradient | blur | image | video.
'remove' leaves only the person on a flat colour (MP4 has no transparency; pick a colour you can key out later)."""
from __future__ import annotations
import numpy as np
import cv2
from .common import log, hex2rgb

MODES = ["none", "remove", "color", "gradient", "blur", "image", "video"]


class Background:
    def __init__(self, mode, W, H, color="#0B4F5C", color2="#071C22", image=None, blur=28, matte=None, fit="cover"):
        if mode not in MODES:
            raise ValueError(f"unknown background mode '{mode}'. Choose from: {', '.join(MODES)}")
        self.mode, self.W, self.H, self.matte, self.blur = mode, W, H, matte, int(blur)
        self.c1, self.c2 = np.array(hex2rgb(color), np.float32), np.array(hex2rgb(color2), np.float32)
        self.cap = None
        self.still = None
        if mode == "remove":
            self.still = np.broadcast_to(self.c1, (H, W, 3)).astype(np.uint8).copy()
        elif mode == "color":
            self.still = np.broadcast_to(self.c1, (H, W, 3)).astype(np.uint8).copy()
        elif mode == "gradient":
            y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
            self.still = np.broadcast_to(self.c1 * (1 - y) + self.c2 * y, (H, W, 3)).astype(np.uint8).copy()
        elif mode == "image":
            im = cv2.imread(str(image)) if image else None
            if im is None:
                raise ValueError(f"background image not readable: {image}")
            self.still = self._cover(im[:, :, ::-1])
        elif mode == "video":
            self.cap = cv2.VideoCapture(str(image))
            if not self.cap.isOpened():
                raise ValueError(f"background video not readable: {image}")
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 25
            self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
            self.last = (-1, None)

    def _cover(self, rgb):
        h, w = rgb.shape[:2]
        s = max(self.W / w, self.H / h)
        r = cv2.resize(rgb, (int(w * s + 1), int(h * s + 1)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        y0, x0 = (r.shape[0] - self.H) // 2, (r.shape[1] - self.W) // 2
        return np.ascontiguousarray(r[y0:y0 + self.H, x0:x0 + self.W])

    def _vframe(self, t):
        i = int(t * self.fps) % self.n
        if self.last[0] == i:
            return self.last[1]
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = self.cap.read()
        out = self._cover(f[:, :, ::-1]) if ok else (self.last[1] if self.last[1] is not None else np.zeros((self.H, self.W, 3), np.uint8))
        self.last = (i, out)
        return out

    def apply(self, frame, t):
        if self.matte is None:
            return frame
        m = self.matte.mask(frame, t)[..., None]
        if self.mode == "blur":
            k = self.blur * 2 + 1
            bg = cv2.GaussianBlur(frame, (k, k), 0)
        elif self.mode == "video":
            bg = self._vframe(t)
        else:
            bg = self.still
        return np.clip(frame * m + bg * (1 - m), 0, 255).astype(np.uint8)
