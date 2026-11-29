"""Motion-graphics building blocks (all optional): blur-sweep text reveal, ghost echo trail, floating perspective cards.
Written from scratch. The look (soft sweep-in text with a motion trail, tilted cards that swing in, ghost trails on the
subject) is a common motion-design vocabulary, studied from public reference reels (ideas only)."""
from __future__ import annotations
import numpy as np
import cv2
from . import textfx as T
from .common import ease_out_cubic, ease_out_back

HOOK_STYLES = ["pop", "sweep", "rise"]
ECHO_MODES = ["none", "emphasis", "always"]


def _smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def blur_reveal(layer, p, mode="sweep", reach=0.35):
    """RGBA text layer -> (layer, dx, dy, opacity) for progress p in 0..1.
    sweep: slides in from the side through a horizontal motion blur. rise: lifts up through a vertical blur."""
    p = min(max(p, 0.0), 1.0)
    k = (1 - ease_out_cubic(p))              # 1 at the start, 0 when settled
    if k < 0.015:
        return layer, 0, 0, 1.0
    h, w = layer.shape[:2]
    n = int(3 + 0.55 * w * k * (0.5 if mode == "sweep" else 0.0) + 0.5 * h * k * (1 if mode == "rise" else 0)) | 1
    n = max(3, min(n, 301 if mode == "sweep" else 91))
    pm = layer.astype(np.float32)
    pm[..., :3] *= pm[..., 3:4] / 255.0          # premultiply so blurred edges do not halo
    pad = n // 2 + 2
    pm = cv2.copyMakeBorder(pm, pad if mode == "rise" else 0, pad if mode == "rise" else 0, pad, pad, cv2.BORDER_CONSTANT, value=0)
    ker = np.zeros((n, n), np.float32)
    if mode == "sweep":
        ker[n // 2, :] = 1.0 / n
    else:
        ker[:, n // 2] = 1.0 / n
    pm = cv2.filter2D(pm, -1, ker)
    a = np.clip(pm[..., 3:4], 1e-3, None)
    out = np.concatenate([np.clip(pm[..., :3] / (a / 255.0), 0, 255), np.clip(pm[..., 3:4], 0, 255)], axis=2).astype(np.uint8)
    out[..., 3] = np.clip(pm[..., 3], 0, 255).astype(np.uint8)
    if mode == "sweep":
        return out, int(k * k * reach * w * 1.2), 0, _smooth(p * 2.2)
    return out, 0, int(k * k * 0.5 * h), _smooth(p * 2.2)


def echo(frame_now, frames_before, strengths):
    """Ghost trail: earlier frames (oldest first) fade in behind the current one; the current frame stays sharp."""
    acc = frame_now.astype(np.float32)
    for f, s in zip(frames_before, strengths):
        acc = acc * (1 - s * 0.5) + f.astype(np.float32) * s * 0.5
    return np.clip(np.maximum(acc, frame_now.astype(np.float32) * 0.88), 0, 255).astype(np.uint8)


def echo_gain(t, emph, mode, win=0.55):
    """0..1 strength of the echo at time t."""
    if mode == "always":
        return 1.0
    if mode != "emphasis":
        return 0.0
    g = 0.0
    for e in emph:
        d = t - e
        if 0 <= d < win:
            g = max(g, np.sin(np.pi * d / win) ** 0.8)
    return float(g)


def card_layer(label, w, h, r, fill, ink, accent, font, s):
    """One flat card (RGBA): rounded rectangle, soft shadow, a label."""
    pad = int(26 * s)
    lay = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    sh = np.zeros((h + 2 * pad, w + 2 * pad), np.uint8)
    cv2.rectangle(sh, (pad + 4, pad + int(14 * s)), (pad + w - 4, pad + h + int(10 * s) - 4), 150, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 14 * s)
    lay[..., 3] = sh
    body = T.rounded_rect(w, h, r, fill, 255)
    T.alpha_over_rgba(lay, body, pad, pad)
    cv2.rectangle(lay, (pad + int(18 * s), pad + int(18 * s)), (pad + int(18 * s) + int(10 * s), pad + int(18 * s) + int(10 * s)), (*accent, 255), -1)
    txt = T.render_word(label, font, int(h * 0.30), fill=ink, pad=0)
    if txt.shape[1] > w * 0.82:
        f = w * 0.82 / txt.shape[1]
        txt = cv2.resize(txt, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    T.alpha_over_rgba(lay, txt, pad + (w - txt.shape[1]) // 2, pad + (h - txt.shape[0]) // 2)
    return lay


def tilt(layer, yaw, pitch, roll, persp=0.0016):
    """Perspective-rotate an RGBA layer about its centre (degrees). Returns the warped layer (same size)."""
    h, w = layer.shape[:2]
    cx, cy = w / 2, h / 2
    ay, ax, az = np.radians(yaw), np.radians(pitch), np.radians(roll)
    Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
    R = Rz @ Rx @ Ry
    pts = np.array([[-cx, -cy, 0], [cx, -cy, 0], [cx, cy, 0], [-cx, cy, 0]], float)
    f = 1.0 / persp
    dst = []
    for p in pts:
        q = R @ p
        z = f / (f - q[2])
        dst.append([cx + q[0] * z, cy + q[1] * z])
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(src, np.float32(dst))
    return cv2.warpPerspective(layer, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
