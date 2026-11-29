"""Arabic-aware text rendering (HarfBuzz/raqm shaping via Pillow) and compositing helpers."""
from __future__ import annotations
import re
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from .common import FONTS, hex2rgb

_AR = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789..")
_LATIN_TO_AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def is_rtl(s: str) -> bool:
    return bool(_AR.search(s))


def to_ascii_digits(s: str) -> str:
    return s.translate(_AR_DIGITS)


def to_arabic_digits(s: str) -> str:
    return s.translate(_LATIN_TO_AR)


def parse_number(w: str):
    """Return float if the token is (or contains) a number like 5, ٣٠, 2.5, 10%, else None."""
    t = to_ascii_digits(w)
    m = re.search(r"\d+(?:\.\d+)?", t)
    return float(m.group()) if m else None


@lru_cache(maxsize=64)
def get_font(name: str, size: int):
    path = FONTS / name
    if not path.exists():
        path = FONTS / "NotoKufiArabic-Bold.ttf"
    try:
        return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        return ImageFont.truetype(str(path), size)


def _kw(txt):
    return {"language": "ar"} if is_rtl(txt) else {}


def text_bbox(txt, font, stroke=0):
    img = Image.new("L", (4, 4))
    d = ImageDraw.Draw(img)
    return d.textbbox((0, 0), txt, font=font, stroke_width=stroke, **_kw(txt))


@lru_cache(maxsize=16)
def _cmap(font_name):
    from fontTools.ttLib import TTFont
    path = FONTS / font_name
    return set(TTFont(str(path)).getBestCmap().keys()) if path.exists() else set()


def _latin_font(font_name):
    if "Black" in font_name:
        return "NotoSans-Black.ttf"
    return "NotoSans-Medium.ttf" if ("Medium" in font_name or "Regular" in font_name) else "NotoSans-Bold.ttf"


_RUN = re.compile(r"([A-Za-z%&@#$+=/*<>_~^|][A-Za-z0-9%&@#$+=/*<>_~^|.\-]*)")


def render_word(txt, font_name, size, fill=(255, 255, 255), stroke=0, stroke_fill=(0, 0, 0),
                shadow=None, pad=None):
    """Return RGBA image of a word or short phrase. Characters the Arabic font lacks (Latin letters, %)
    are drawn with a Latin font run. shadow = (dx, dy, blur, (r,g,b), alpha)."""
    cm = _cmap(font_name)
    if cm and any((ord(c) not in cm) and ord(c) > 32 for c in txt):
        # split into runs by glyph coverage: characters the primary font lacks go to the Latin font
        lat = _latin_font(font_name)
        runs, cur, cur_lat = [], "", None
        for c in txt:
            if c.isspace():
                if cur:
                    runs.append((cur, cur_lat))
                cur, cur_lat = "", None
                continue
            is_lat = ord(c) not in cm
            if cur_lat is not None and is_lat != cur_lat:
                runs.append((cur, cur_lat))
                cur = ""
            cur, cur_lat = cur + c, is_lat
        if cur:
            runs.append((cur, cur_lat))
        mp = pad if (pad is not None or shadow) else int(stroke + size * 0.03)  # tight pads so runs sit together
        parts = [_render_single(r, lat if il else font_name, size * (0.92 if il else 1.0), fill, stroke, stroke_fill, shadow, mp)
                 for r, il in runs]
        if len(parts) == 1:
            return parts[0]
        return hstack_rgba(parts, gap=int(size * 0.14) if " " in txt.strip() else 0, rtl=is_rtl(txt))
    return _render_single(txt, font_name, size, fill, stroke, stroke_fill, shadow, pad)


def _render_single(txt, font_name, size, fill, stroke, stroke_fill, shadow, pad):
    """Single run, single font."""
    size = int(size)
    font = get_font(font_name, int(size))
    pad = pad if pad is not None else int(stroke + size * 0.12 + (shadow[2] * 2 + max(abs(shadow[0]), abs(shadow[1])) if shadow else 0))
    x0, y0, x1, y1 = text_bbox(txt, font, stroke)
    w, h = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    img = Image.new("RGBA", (max(w, 2), max(h, 2)), (0, 0, 0, 0))
    if shadow:
        dx, dy, blur, col, al = shadow
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - x0 + dx, pad - y0 + dy), txt, font=font, fill=col + (int(255 * al),),
                                stroke_width=stroke, stroke_fill=col + (int(255 * al),), **_kw(txt))
        if blur:
            arr = cv2.GaussianBlur(np.array(sh), (0, 0), blur)
            sh = Image.fromarray(arr)
        img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)
    d.text((pad - x0, pad - y0), txt, font=font, fill=tuple(fill) + (255,), stroke_width=stroke,
           stroke_fill=tuple(stroke_fill) + (255,), **_kw(txt))
    return np.array(img)


def hstack_rgba(parts, gap=0, valign="center", rtl=True):
    """Compose RGBA images in a row. rtl=True places first part at the right."""
    parts = list(parts)
    if not parts:
        return np.zeros((2, 2, 4), np.uint8)
    if rtl:
        parts = parts[::-1]
    H = max(p.shape[0] for p in parts)
    W = sum(p.shape[1] for p in parts) + gap * (len(parts) - 1)
    out = np.zeros((H, W, 4), np.uint8)
    x = 0
    for p in parts:
        y = (H - p.shape[0]) // 2 if valign == "center" else H - p.shape[0]
        alpha_over_rgba(out, p, x, y)
        x += p.shape[1] + gap
    return out


def vstack_rgba(rows, gap=0):
    rows = list(rows)
    W = max(r.shape[1] for r in rows)
    H = sum(r.shape[0] for r in rows) + gap * (len(rows) - 1)
    out = np.zeros((H, W, 4), np.uint8)
    y = 0
    for r in rows:
        alpha_over_rgba(out, r, (W - r.shape[1]) // 2, y)
        y += r.shape[0] + gap
    return out


def alpha_over_rgba(dst: np.ndarray, src: np.ndarray, x: int, y: int):
    """Composite RGBA src onto RGBA dst in place (straight alpha)."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    sa, da = s[..., 3:4] / 255, d[..., 3:4] / 255
    oa = sa + da * (1 - sa)
    oc = (s[..., :3] * sa + d[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1, :3] = oc.astype(np.uint8)
    dst[y0:y1, x0:x1, 3] = (oa[..., 0] * 255).astype(np.uint8)


def blend(dst: np.ndarray, src: np.ndarray, x: int, y: int, opacity=1.0):
    """Composite RGBA src onto RGB dst in place at top-left (x, y)."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0 or opacity <= 0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = (s[..., 3:4].astype(np.float32) / 255.0) * opacity
    roi = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (roi * (1 - a) + s[..., :3].astype(np.float32) * a).astype(np.uint8)


def place_center(dst, layer, cx, cy, scale=1.0, rot=0.0, opacity=1.0, max_frac=0.95):
    """Scale/rotate an RGBA layer about its centre and composite centred at (cx, cy).
    Layers are shrunk so they never run past the frame edges (max_frac of the frame width)."""
    if layer is None or opacity <= 0:
        return
    fw = layer.shape[1] * scale
    if fw > dst.shape[1] * max_frac:
        scale *= dst.shape[1] * max_frac / fw
    if abs(scale - 1) > 1e-3 or abs(rot) > 1e-3:
        h, w = layer.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
        nw, nh = int(abs(w * scale * np.cos(np.radians(rot))) + abs(h * scale * np.sin(np.radians(rot)))) + 2, \
                 int(abs(h * scale * np.cos(np.radians(rot))) + abs(w * scale * np.sin(np.radians(rot)))) + 2
        M[0, 2] += nw / 2 - w / 2
        M[1, 2] += nh / 2 - h / 2
        layer = cv2.warpAffine(layer, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    h, w = layer.shape[:2]
    blend(dst, layer, int(cx - w / 2), int(cy - h / 2), opacity)


def rounded_rect(w, h, r, color, alpha=255):
    img = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=tuple(color) + (alpha,))
    return np.array(img)


def vignette(W, H, strength=0.35):
    y, x = np.ogrid[:H, :W]
    d = ((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2
    return (1 - strength * np.clip(d, 0, 1.4) / 1.4).astype(np.float32)[..., None]


def gradient_bg(W, H, c1, c2, angle=90):
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a, b = np.array(c1, np.float32), np.array(c2, np.float32)
    return np.broadcast_to((a * (1 - t) + b * t), (H, W, 3)).astype(np.uint8).copy()
