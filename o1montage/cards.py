"""Procedural scenes (motion graphics + 3D) and overlays (hook, lower third, progress, CTA, logo line)."""
from __future__ import annotations
import re
import numpy as np
import cv2
from .common import hex2rgb, ease_out_back, ease_out_cubic, ease_in_out
from . import textfx as T
from .three_d import extrude_text, draw_solid, MESHES


_BG_CACHE: dict = {}


class Brand:
    def __init__(self, b):
        self.b = b
        for k in ("ink", "petrol", "sand", "coral", "mint", "white", "yellow"):
            setattr(self, k, hex2rgb(b[k]))
        self.display, self.body, self.soft = b["font_display"], b["font_body"], b["font_soft"]


def animated_bg(W, H, t, br: Brand, kind="grid"):
    """Moving background in brand colours."""
    key = (W, H, br.petrol, br.ink)
    if key not in _BG_CACHE:
        top = np.array(br.petrol, np.float32) * 0.55 + np.array(br.ink, np.float32) * 0.45
        _BG_CACHE[key] = T.gradient_bg(W, H, tuple(int(c) for c in top), br.ink)
    img = _BG_CACHE[key].copy()
    s = W / 1080
    if kind == "grid":
        step = int(90 * s)
        off = int((t * 40 * s) % step)
        col = tuple(int(c * 0.35 + 25) for c in br.petrol)
        for x in range(-step, W + step, step):
            cv2.line(img, (x + off, 0), (x + off, H), col, 1, cv2.LINE_AA)
        for y in range(-step, H + step, step):
            cv2.line(img, (0, y + off), (W, y + off), col, 1, cv2.LINE_AA)
    elif kind == "dots":
        rng = np.random.default_rng(5)
        for i in range(60):
            x, y = rng.random() * W, (rng.random() * H - t * (20 + 40 * rng.random()) * s) % H
            cv2.circle(img, (int(x), int(y)), int((2 + 4 * rng.random()) * s), tuple(int(c) for c in br.mint), -1, cv2.LINE_AA)
    # soft glow blob
    gx, gy = W * (0.5 + 0.25 * np.sin(t * 0.6)), H * (0.35 + 0.1 * np.cos(t * 0.5))
    sw, sh = 48, max(int(48 * H / W), 2)  # glow is soft: compute tiny, upscale
    glow = np.zeros((sh, sw, 3), np.float32)
    cv2.circle(glow, (int(gx / W * sw), int(gy / H * sh)), int(sw * 0.5), tuple(float(c) * 0.25 for c in br.petrol), -1)
    glow = cv2.resize(cv2.GaussianBlur(glow, (0, 0), sw * 0.18), (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.add(img, glow.astype(np.uint8))


# ----------------------------------------------------------------------------- scene cards
class Card:
    """get(t, dur) -> RGB frame. Subclass or use the factories below."""
    name = "card"

    def __init__(self, W, H, brand: Brand, text="", **kw):
        self.W, self.H, self.br, self.text, self.kw = W, H, brand, text, kw
        self.s = W / 1080
        self.cache = {}

    def duration(self):
        return None

    def get(self, t, dur):
        raise NotImplementedError


class KineticCard(Card):
    """Words slam in one after another over an animated grid."""
    name = "kinetic"

    def get(self, t, dur):
        W, H, s, br = self.W, self.H, self.s, self.br
        img = animated_bg(W, H, t, br, "grid")
        words = self.text.split() or [""]
        per = max(dur / len(words), 0.15)
        # show up to 3 words stacked, newest highlighted
        cur = min(int(t / per), len(words) - 1)
        lo = max(0, cur - 2)
        y = H * (0.5 - 0.08 * (cur - lo))
        for i in range(lo, cur + 1):
            k = ("w", i, cur == i)
            if k not in self.cache:
                self.cache[k] = T.render_word(words[i], br.display, int(150 * s), fill=br.sand if cur == i else br.white,
                                              stroke=int(8 * s), stroke_fill=br.ink, shadow=(0, int(10 * s), int(6 * s), (0, 0, 0), 0.5))
                if self.cache[k].shape[1] > W * 0.92:
                    f = W * 0.92 / self.cache[k].shape[1]
                    self.cache[k] = cv2.resize(self.cache[k], None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            age = t - i * per
            sc = 0.6 + 0.4 * ease_out_back(age / 0.22) if i == cur else 1.0
            T.place_center(img, self.cache[k], W / 2, y, sc, 0, min(1, age / 0.06 + 0.2))
            y += self.cache[k].shape[0] * 0.92
        return img


class NumbersCard(Card):
    name = "numbers"

    def get(self, t, dur):
        W, H, s, br = self.W, self.H, self.s, self.br
        img = animated_bg(W, H, t, br, "dots")
        val = float(self.kw.get("value", 0))
        suffix = self.kw.get("suffix", "")
        p = ease_out_cubic(t / max(min(dur * 0.6, 1.4), 0.4))
        shown = val * p
        txt = f"{shown:.1f}" if (val != int(val) and p < 1) else (f"{val:g}" if p >= 1 else f"{int(shown)}") 
        txt += suffix
        k = ("n", txt)
        if k not in self.cache:
            if len(self.cache) > 300:
                self.cache.clear()
            self.cache[k] = T.render_word(txt, br.display, int(380 * s), fill=br.sand, stroke=int(10 * s), stroke_fill=br.ink,
                                          shadow=(0, int(16 * s), int(10 * s), (0, 0, 0), 0.55))
            if self.cache[k].shape[1] > W * 0.92:
                f = W * 0.92 / self.cache[k].shape[1]
                self.cache[k] = cv2.resize(self.cache[k], None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        T.place_center(img, self.cache[k], W / 2, H * 0.42, 0.9 + 0.1 * ease_out_back(t / 0.3))
        lab = self.text
        if lab:
            kk = ("l", lab)
            if kk not in self.cache:
                self.cache[kk] = T.render_word(lab, br.body, int(70 * s), fill=br.white, stroke=int(6 * s), stroke_fill=br.ink)
                if self.cache[kk].shape[1] > W * 0.9:
                    f = W * 0.9 / self.cache[kk].shape[1]
                    self.cache[kk] = cv2.resize(self.cache[kk], None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            T.place_center(img, self.cache[kk], W / 2, H * 0.62, 1, 0, min(1, max(0, (t - 0.3) / 0.25)))
        return img


class BarsCard(Card):
    name = "bars"

    def get(self, t, dur):
        W, H, s, br = self.W, self.H, self.s, self.br
        img = animated_bg(W, H, t, br, "grid")
        vals = self.kw.get("values", [30, 55, 80, 100])
        labels = self.kw.get("labels", [""] * len(vals))
        n = len(vals)
        bw = int(W * 0.15)
        gap = int((W * 0.8 - n * bw) / max(n - 1, 1)) if n > 1 else 0
        x0 = int(W * 0.1)
        base = int(H * 0.68)
        mx = max(vals)
        cols = [br.mint, br.sand, br.coral, br.white]
        for i, v in enumerate(vals):
            p = ease_out_back((t - 0.12 * i) / 0.5) if t > 0.12 * i else 0
            h = int(H * 0.38 * v / mx * max(p, 0))
            x = x0 + i * (bw + gap)
            cv2.rectangle(img, (x, base - h), (x + bw, base), cols[i % 4], -1, cv2.LINE_AA)
            cv2.rectangle(img, (x, base - h), (x + bw, base), br.ink, int(4 * s), cv2.LINE_AA)
            if labels[i]:
                l = T.render_word(str(labels[i]), br.body, int(44 * s), fill=br.white, stroke=int(4 * s), stroke_fill=br.ink)
                T.place_center(img, l, x + bw / 2, base + int(60 * s))
        if self.text:
            k = ("t", self.text)
            if k not in self.cache:
                self.cache[k] = T.render_word(self.text, br.display, int(86 * s), fill=br.sand, stroke=int(8 * s), stroke_fill=br.ink)
                if self.cache[k].shape[1] > W * 0.9:
                    f = W * 0.9 / self.cache[k].shape[1]
                    self.cache[k] = cv2.resize(self.cache[k], None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            T.place_center(img, self.cache[k], W / 2, H * 0.2)
        return img


class SolidCard(Card):
    name = "3d"

    def get(self, t, dur):
        W, H, s, br = self.W, self.H, self.s, self.br
        img = animated_bg(W, H, t, br, "dots")
        mesh = self.kw.get("mesh", "cube")
        sc = int(W * (0.2 if mesh != "torus" else 0.26)) * (0.85 + 0.15 * ease_out_back(t / 0.5))
        draw_solid(img, mesh, cx=W / 2, cy=H * 0.40, scale=sc, rot=(0.6 + t * 0.9, 0.4 + t * 1.3, 0.2 + t * 0.4),
                   color=br.mint, edge=br.ink)
        if self.text:
            yaw = int(np.clip(round((1 - ease_out_cubic(t / 0.6)) * 60 / 4) * 4, -60, 60))
            k = ("x", yaw)
            if k not in self.cache:
                self.cache[k] = extrude_text(self.text, int(120 * s), yaw=yaw, pitch=6, depth=int(26 * s), front=br.sand, side=br.petrol,
                                             font_name=br.display)
            L = self.cache[k]
            if L.shape[1] > W * 0.92:
                f = W * 0.92 / L.shape[1]
                L = cv2.resize(L, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            T.place_center(img, L, W / 2, H * 0.72, 1.0, 0, min(1, t / 0.25))
        return img


class ListCard(Card):
    name = "list"

    def get(self, t, dur):
        W, H, s, br = self.W, self.H, self.s, self.br
        img = animated_bg(W, H, t, br, "grid")
        items = self.kw.get("items", [])
        y = H * 0.30
        for i, it in enumerate(items):
            a = 0.35 + i * 0.45
            if t < a:
                continue
            p = ease_out_back((t - a) / 0.3)
            k = ("i", it)
            if k not in self.cache:
                txt = T.render_word(it, br.body, int(64 * s), fill=br.white, stroke=int(5 * s), stroke_fill=br.ink)
                if txt.shape[1] > W * 0.7:
                    f = W * 0.7 / txt.shape[1]
                    txt = cv2.resize(txt, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
                row = np.zeros((int(txt.shape[0] + 30 * s), int(W * 0.9), 4), np.uint8)
                row[:] = (*br.petrol, 190)
                row = T.rounded_rect(row.shape[1], row.shape[0], int(28 * s), br.petrol, 215)
                T.alpha_over_rgba(row, txt, row.shape[1] - txt.shape[1] - int(40 * s), (row.shape[0] - txt.shape[0]) // 2)
                # check mark disc on the left
                cv2.circle(row, (int(60 * s), row.shape[0] // 2), int(26 * s), (*br.mint, 255), -1, cv2.LINE_AA)
                cv2.polylines(row, [np.array([[int(48 * s), row.shape[0] // 2], [int(58 * s), row.shape[0] // 2 + int(11 * s)],
                                              [int(76 * s), row.shape[0] // 2 - int(12 * s)]], np.int32)], False, (*br.ink, 255), int(6 * s), cv2.LINE_AA)
                self.cache[k] = row
            r = self.cache[k]
            T.place_center(img, r, W / 2 + (1 - p) * W * 0.3, y, 1, 0, min(1, p))
            y += r.shape[0] + 30 * s
        if self.text:
            k = ("h", self.text)
            if k not in self.cache:
                self.cache[k] = T.render_word(self.text, br.display, int(88 * s), fill=br.sand, stroke=int(8 * s), stroke_fill=br.ink)
                if self.cache[k].shape[1] > W * 0.9:
                    f = W * 0.9 / self.cache[k].shape[1]
                    self.cache[k] = cv2.resize(self.cache[k], None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            T.place_center(img, self.cache[k], W / 2, H * 0.17)
        return img


LOGO_PATH = [(0.18, 0.62), (0.18, 0.30), (0.40, 0.30), (0.40, 0.62), (0.62, 0.62), (0.62, 0.30), (0.84, 0.30), (0.84, 0.62)]


def draw_logo_line(img, p, br: Brand, cx, cy, size, width=14):
    """The 'connected line' brand mark, drawn progressively (p in 0..1)."""
    pts = np.array([[cx + (x - 0.5) * size, cy + (y - 0.5) * size] for x, y in LOGO_PATH])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    total = seg.sum() * min(max(p, 0), 1)
    layer = np.zeros(img.shape, np.uint8)
    acc, last = 0.0, pts[0]
    for i, L in enumerate(seg):
        if acc + L <= total:
            cv2.line(layer, tuple(pts[i].astype(int)), tuple(pts[i + 1].astype(int)), br.sand, width, cv2.LINE_AA)
            acc += L
            last = pts[i + 1]
        else:
            f = (total - acc) / L
            end = pts[i] + (pts[i + 1] - pts[i]) * f
            cv2.line(layer, tuple(pts[i].astype(int)), tuple(end.astype(int)), br.sand, width, cv2.LINE_AA)
            last = end
            break
    glow = cv2.GaussianBlur(layer, (0, 0), width * 1.6)
    img[:] = np.clip(img.astype(np.float32) + glow * 0.8, 0, 255).astype(np.uint8)
    mask = layer.any(axis=2)
    img[mask] = layer[mask]
    if 0 < p < 1:
        cv2.circle(img, tuple(last.astype(int)), int(width * 0.9), br.coral, -1, cv2.LINE_AA)


class LogoCard(Card):
    name = "logo"

    def get(self, t, dur):
        W, H, s, br = self.W, self.H, self.s, self.br
        img = animated_bg(W, H, t, br, "grid")
        draw_logo_line(img, t / max(min(dur * 0.55, 1.6), 0.6), br, W / 2, H * 0.38, W * 0.55, int(16 * s))
        name = self.text or br.b["name"]
        k = ("n", name)
        if k not in self.cache:
            self.cache[k] = T.render_word(name, br.display, int(130 * s), fill=br.sand, stroke=int(8 * s), stroke_fill=br.ink,
                                          shadow=(0, int(10 * s), int(8 * s), (0, 0, 0), 0.5))
        T.place_center(img, self.cache[k], W / 2, H * 0.60, 0.9 + 0.1 * ease_out_back((t - 0.8) / 0.4), 0, min(max((t - 0.7) / 0.3, 0), 1))
        h = self.kw.get("tag", br.b.get("handle", ""))
        if h:
            kk = ("h", h)
            if kk not in self.cache:
                self.cache[kk] = T.render_word(h, br.body, int(54 * s), fill=br.mint, stroke=int(4 * s), stroke_fill=br.ink)
            T.place_center(img, self.cache[kk], W / 2, H * 0.68, 1, 0, min(max((t - 1.1) / 0.3, 0), 1))
        return img


class FloatCards(Card):
    """Tilted cards swing in one after another and float, over a soft warm gradient (labels from text split by | or ;)."""
    name = "floatcards"

    def get(self, t, dur):
        from . import motion as MO
        W, H, s, br = self.W, self.H, self.s, self.br
        key = ("bg",)
        if key not in self.cache:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.42) / H) ** 2)
            k = np.clip(1 - d * 1.5, 0, 1)[..., None]
            sand = np.array(br.sand, np.float32); coral = np.array(br.coral, np.float32)
            self.cache[key] = (sand * (0.55 + 0.45 * k) + coral * 0.0 * k + (np.array([255, 255, 255], np.float32) * 0.0)).astype(np.float32)
            glow = np.exp(-(((xx - W * 0.7) / W) ** 2 + ((yy - H * 0.3) / H) ** 2) * 9)[..., None]
            self.cache[key] = np.clip(self.cache[key] * (1 - 0.35 * glow) + coral * 0.35 * glow, 0, 255).astype(np.uint8)
        img = self.cache[key].copy()
        labels = [x.strip() for x in re.split(r"[|;]", self.text) if x.strip()] or ["01", "World", "Montage"]
        n = len(labels)
        cw, ch = int(W * 0.56), int(W * 0.30)
        per = max(min(dur / (n + 1), 0.5), 0.12)
        for i, lab in enumerate(labels):
            age = t - i * per
            if age < 0:
                continue
            kk = ("c", i)
            if kk not in self.cache:
                self.cache[kk] = MO.card_layer(lab, cw, ch, int(30 * s), br.white, br.ink, br.coral, br.display, s)
            p = min(age / 0.7, 1.0)
            e = ease_out_back(p, 1.2) if p < 1 else 1.0
            yaw = (1 - e) * (-75 if i % 2 == 0 else 75) + 7 * np.sin(t * 1.1 + i)
            pitch = (1 - e) * 20 + 4 * np.cos(t * 0.9 + i * 2)
            roll = (-6 if i % 2 == 0 else 6) * (0.4 + 0.6 * (1 - p)) 
            lay = MO.tilt(self.cache[kk], yaw, pitch, roll)
            cx = W * (0.5 + (0.12 if i % 2 == 0 else -0.12)) + (1 - p) * (W * 0.4 if i % 2 == 0 else -W * 0.4)
            cy = H * (0.28 + 0.19 * i) + 8 * s * np.sin(t * 1.3 + i * 1.7)
            T.place_center(img, lay, cx, cy, 1.0, 0, min(1.0, age / 0.2), max_frac=1.5)
        return img


class StockCard(Card):
    """Stock image / video with Ken Burns, brand tint and slight vignette."""
    name = "stock"

    def __init__(self, W, H, brand, text="", src=None, **kw):
        super().__init__(W, H, brand, text, **kw)
        self.src = src
        self.vig = T.vignette(W, H, 0.45)
        self.dir = kw.get("dir", 1)

    def get(self, t, dur):
        from .sources import render_view
        p = t / max(dur, 0.1)
        z = 1.05 + 0.14 * p if self.dir > 0 else 1.19 - 0.14 * p
        fr = self.src.get(t % max(self.src.duration, 0.1) if getattr(self.src, "duration", 1e9) < 1e8 else t)
        out = render_view(fr, self.W, self.H, z, 0.5 + 0.06 * (p - 0.5) * self.dir, 0.5)
        out = (out.astype(np.float32) * self.vig).astype(np.uint8)
        tint = np.array(self.br.petrol, np.float32)
        return np.clip(out * 0.9 + tint * 0.1, 0, 255).astype(np.uint8)


def make_card(kind, W, H, brand: Brand, text="", **kw):
    kind = kind.lower()
    return {"kinetic": KineticCard, "numbers": NumbersCard, "bars": BarsCard, "3d": SolidCard, "list": ListCard,
            "logo": LogoCard, "floatcards": FloatCards}[kind](W, H, brand, text, **kw)


# ----------------------------------------------------------------------------- overlays
class Overlay:
    def __init__(self, start, end):
        self.start, self.end = start, end

    def draw(self, frame, t):
        raise NotImplementedError


class HookTitle(Overlay):
    def __init__(self, text, start, end, W, H, br: Brand, style="pop"):
        super().__init__(start, end)
        s = W / 1080
        self.W, self.H = W, H
        self.style = style
        ws = text.split()
        lines = [text] if len(text) <= 16 or len(ws) < 2 else [" ".join(ws[:(len(ws) + 1) // 2]), " ".join(ws[(len(ws) + 1) // 2:])]
        rows = [T.render_word(l, br.display, int(112 * s), fill=br.white, stroke=int(10 * s), stroke_fill=br.ink,
                              shadow=(0, int(8 * s), int(6 * s), (0, 0, 0), 0.6)) for l in lines]
        layer = T.vstack_rgba(rows, gap=int(4 * s))
        if layer.shape[1] > W * 0.92:
            f = W * 0.92 / layer.shape[1]
            layer = cv2.resize(layer, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        self.layer = layer

    def draw(self, frame, t):
        if self.style in ("sweep", "rise"):
            from . import motion as MO
            p = (t - self.start) / 0.7
            b = (self.end - t) / 0.2
            lay, dx, dy, op = MO.blur_reveal(self.layer, p, self.style)
            T.place_center(frame, lay, self.W / 2 + dx, self.H * 0.22 + dy, 1.0, 0, max(min(op, b, 1), 0), max_frac=1.6)
            return
        a = (t - self.start) / 0.25
        b = (self.end - t) / 0.2
        T.place_center(frame, self.layer, self.W / 2, self.H * 0.22, 0.8 + 0.2 * ease_out_back(a), 0, max(min(a * 2, b, 1), 0))


class LowerThird(Overlay):
    def __init__(self, name, role, start, end, W, H, br: Brand):
        super().__init__(start, end)
        s = W / 1080
        self.W, self.H, self.s = W, H, s
        n = T.render_word(name, br.display, int(54 * s), fill=br.ink, pad=int(8 * s))
        r = T.render_word(role, br.soft, int(38 * s), fill=br.ink, pad=int(6 * s)) if role else None
        inner = T.vstack_rgba([n] + ([r] if r is not None else []), gap=0)
        w, h = inner.shape[1] + int(70 * s), inner.shape[0] + int(30 * s)
        box = T.rounded_rect(w, h, int(24 * s), br.sand, 245)
        cv2.rectangle(box, (0, 0), (int(12 * s), h), (*br.coral, 255), -1)
        T.alpha_over_rgba(box, inner, (w - inner.shape[1]) // 2 + int(6 * s), (h - inner.shape[0]) // 2)
        self.box = box

    def draw(self, frame, t):
        a = ease_out_cubic((t - self.start) / 0.4)
        b = ease_out_cubic((self.end - t) / 0.3)
        x = int(self.W * 0.06 - (1 - min(a, b)) * self.box.shape[1] * 1.2)
        T.blend(frame, self.box, x, int(self.H * 0.70), 1.0)


class ProgressBar(Overlay):
    """Full-width rectangular bar: a faint track from the first frame, a solid fill that grows smoothly to the end."""

    def __init__(self, total, W, H, br: Brand, color=None, height=None, pos="bottom", track=0.28):
        super().__init__(0, total)
        from .common import hex2rgb
        self.total, self.W, self.H = total, W, H
        self.col = np.array(hex2rgb(color) if color else br.coral, np.float32)
        self.h = max(int(round((height if height else 10) * W / 1080)), 2)
        if pos not in ("bottom", "top", "bottom-safe"):
            raise ValueError("progress_pos must be bottom, top or bottom-safe")
        self.y0 = {"top": 0, "bottom": H - self.h, "bottom-safe": H - int(H * 0.115) - self.h}[pos]
        self.track = float(track)

    def draw(self, frame, t):
        y0, y1 = self.y0, self.y0 + self.h
        reg = frame[y0:y1].astype(np.float32)
        if self.track > 0:
            reg = reg * (1 - self.track) + 255.0 * self.track
        x = self.W * min(max(t / self.total, 0), 1)
        n = int(x)
        reg[:, :n] = self.col
        if n < self.W:
            f = x - n
            reg[:, n] = reg[:, n] * (1 - f) + self.col * f
        frame[y0:y1] = np.clip(reg, 0, 255).astype(np.uint8)


class CTAEnd(Overlay):
    def __init__(self, text, handle, start, end, W, H, br: Brand):
        super().__init__(start, end)
        s = W / 1080
        self.W, self.H = W, H
        t1 = T.render_word(text, br.display, int(78 * s), fill=br.ink, pad=int(8 * s))
        t2 = T.render_word(handle, br.body, int(52 * s), fill=br.petrol, pad=int(6 * s)) if handle else None
        inner = T.vstack_rgba([t1] + ([t2] if t2 is not None else []), gap=int(6 * s))
        bw = min(int(inner.shape[1] + 120 * s), int(W * 0.94))
        if inner.shape[1] > bw - 60 * s:
            f = (bw - 60 * s) / inner.shape[1]
            inner = cv2.resize(inner, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        bh = inner.shape[0] + int(60 * s)
        box = T.rounded_rect(bw, bh, int(40 * s), br.sand, 250)
        T.alpha_over_rgba(box, inner, (bw - inner.shape[1]) // 2, (bh - inner.shape[0]) // 2)
        self.box = box

    def draw(self, frame, t):
        a = ease_out_back((t - self.start) / 0.45)
        T.place_center(frame, self.box, self.W / 2, self.H * 0.50, 0.7 + 0.3 * a, 0, min(1, (t - self.start) / 0.15))
