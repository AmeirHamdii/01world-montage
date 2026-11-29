"""Vector sticker icons that pop in above a spoken keyword. Drawn in code (no font or image licences).
Use: stickers={"word": "icon"} or auto_stickers=True for a small AR/EN keyword map."""
from __future__ import annotations
import math
import numpy as np
import cv2
from .common import ease_out_back

ICONS = ["star", "check", "cross", "bolt", "heart", "arrow", "clock", "pin", "dollar", "warning", "spark"]

AUTO = {
    "star": ["مهم", "أهم", "important", "best", "أحسن", "افضل", "أفضل"],
    "clock": ["وقت", "time", "ساعة", "سريع", "fast", "دلوقتي", "now"],
    "dollar": ["فلوس", "مال", "سعر", "money", "price", "cost", "ربح", "profit"],
    "check": ["صح", "تمام", "yes", "done", "ناجح"],
    "cross": ["غلط", "ممنوع", "no", "wrong", "never", "مش"],
    "bolt": ["قوة", "طاقة", "power", "energy", "بسرعة"],
    "heart": ["حب", "love", "قلب", "عشق"],
    "warning": ["خطر", "انتبه", "تحذير", "careful", "warning"],
    "pin": ["مكان", "موقع", "location", "place"],
    "arrow": ["ابدأ", "ابدا", "next", "start", "التالي"],
    "spark": ["جديد", "new", "سحر", "magic"],
}


def _poly(img, pts, col):
    cv2.fillPoly(img, [np.array(pts, np.int32)], col, cv2.LINE_AA)


def draw_icon(name, size, color=(255, 138, 112)):
    """RGBA icon on a rounded sand badge with a dark outline, `size` px square."""
    if name not in ICONS:
        raise ValueError(f"unknown sticker icon '{name}'. choose: {', '.join(ICONS)}")
    S = size * 4
    img = np.zeros((S, S, 4), np.uint8)
    c = S // 2
    cv2.circle(img, (c, c), int(S * 0.47), (14, 58, 67, 255), -1, cv2.LINE_AA)       # dark petrol outline
    cv2.circle(img, (c, c), int(S * 0.43), (247, 242, 231, 255), -1, cv2.LINE_AA)    # sand badge
    col = (*color, 255)
    ink = (14, 58, 67, 255)
    r = S * 0.26
    if name == "star":
        pts = [(c + (r if i % 2 == 0 else r * 0.45) * math.sin(i * math.pi / 5), c - (r if i % 2 == 0 else r * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
        _poly(img, pts, col)
    elif name == "check":
        cv2.polylines(img, [np.array([(c - r * .8, c), (c - r * .2, c + r * .6), (c + r * .85, c - r * .6)], np.int32)], False, (143, 214, 196, 255), int(S * 0.09), cv2.LINE_AA)
    elif name == "cross":
        for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
            cv2.line(img, (int(c + a[0] * r * .75), int(c + a[1] * r * .75)), (int(c + b[0] * r * .75), int(c + b[1] * r * .75)), col, int(S * 0.09), cv2.LINE_AA)
    elif name == "bolt":
        _poly(img, [(c + r * .15, c - r), (c - r * .6, c + r * .1), (c - r * .05, c + r * .1), (c - r * .2, c + r), (c + r * .6, c - r * .15), (c + r * .05, c - r * .15)], col)
    elif name == "heart":
        for dx in (-1, 1):
            cv2.circle(img, (int(c + dx * r * .48), int(c - r * .2)), int(r * .55), col, -1, cv2.LINE_AA)
        _poly(img, [(c - r * 1.0, c - r * .05), (c + r * 1.0, c - r * .05), (c, c + r * 1.0)], col)
    elif name == "arrow":
        _poly(img, [(c - r, c - r * .3), (c + r * .2, c - r * .3), (c + r * .2, c - r * .85), (c + r, c), (c + r * .2, c + r * .85), (c + r * .2, c + r * .3), (c - r, c + r * .3)], col)
    elif name == "clock":
        cv2.circle(img, (c, c), int(r), ink, int(S * 0.045), cv2.LINE_AA)
        cv2.line(img, (c, c), (c, int(c - r * .6)), col, int(S * 0.05), cv2.LINE_AA)
        cv2.line(img, (c, c), (int(c + r * .45), int(c + r * .2)), col, int(S * 0.05), cv2.LINE_AA)
    elif name == "pin":
        cv2.circle(img, (c, int(c - r * .25)), int(r * .7), col, -1, cv2.LINE_AA)
        _poly(img, [(c - r * .62, c + r * .05), (c + r * .62, c + r * .05), (c, c + r * 1.0)], col)
        cv2.circle(img, (c, int(c - r * .25)), int(r * .28), (247, 242, 231, 255), -1, cv2.LINE_AA)
    elif name == "dollar":
        cv2.putText(img, "$", (int(c - r * .5), int(c + r * .55)), cv2.FONT_HERSHEY_DUPLEX, S / 52.0, col, int(S * 0.06), cv2.LINE_AA)
    elif name == "warning":
        _poly(img, [(c, c - r), (c + r * 1.0, c + r * .8), (c - r * 1.0, c + r * .8)], col)
        cv2.line(img, (c, int(c - r * .3)), (c, int(c + r * .3)), (247, 242, 231, 255), int(S * 0.05), cv2.LINE_AA)
        cv2.circle(img, (c, int(c + r * .55)), int(S * 0.03), (247, 242, 231, 255), -1, cv2.LINE_AA)
    elif name == "spark":
        pts = []
        for i in range(8):
            rr = r if i % 2 == 0 else r * 0.28
            pts.append((c + rr * math.sin(i * math.pi / 4), c - rr * math.cos(i * math.pi / 4)))
        _poly(img, pts, col)
    return cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)


def pick_stickers(words, mapping=None, auto=False, max_count=6, min_gap=2.5):
    """-> [{icon, start, end}] from an explicit {word: icon} map and/or the auto keyword map (reviewed text only)."""
    rev = {}
    for icon, ws in (AUTO.items() if auto else []):
        for w in ws:
            rev[w] = icon
    for w, icon in (mapping or {}).items():
        rev[w] = icon
    out, last = [], -1e9
    for w in words:
        k = w["w"].strip(".,!؟?،؛:\"'").lower()
        if k in rev and w["start"] - last >= min_gap and len(out) < max_count:
            out.append({"icon": rev[k], "start": w["start"], "end": w["start"] + 1.4})
            last = w["start"]
    return out


class Sticker:
    """Pops in above the caption area on its word, holds, fades out."""

    def __init__(self, icon, start, end, W, H, y=0.555, size=0.14):
        self.start, self.end = start, end
        self.W, self.H = W, H
        self.img = draw_icon(icon, max(int(W * size), 24))
        self.y = y

    def draw(self, frame, t):
        d = t - self.start
        sc = 0.55 + 0.45 * ease_out_back(min(max(d / 0.28, 0), 1))
        op = min(1.0, d / 0.1, (self.end - t) / 0.25)
        if op <= 0:
            return
        bw = max(int(self.img.shape[1] * sc), 2)
        im = cv2.resize(self.img, (bw, bw), interpolation=cv2.INTER_AREA)
        x0, y0 = int(self.W / 2 - bw / 2), int(self.H * self.y - bw / 2)
        x1, y1 = min(x0 + bw, self.W), min(y0 + bw, self.H)
        if x0 < 0 or y0 < 0 or x1 <= x0 or y1 <= y0:
            return
        sub = im[: y1 - y0, : x1 - x0]
        a = (sub[..., 3:4].astype(np.float32) / 255.0) * op
        frame[y0:y1, x0:x1] = (frame[y0:y1, x0:x1] * (1 - a) + sub[..., :3] * a).astype(np.uint8)
