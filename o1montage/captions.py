"""Seven Arabic caption styles, word-timed. Each style draws onto an RGB frame in place."""
from __future__ import annotations
import re
import numpy as np
import cv2
from .common import hex2rgb, ease_out_back, ease_out_cubic, ease_in_out
from . import textfx as T
from .three_d import extrude_text

STYLES = ["hormozi", "mrbeast", "behind", "podcast", "cinematic", "motion3d", "numbers", "neon", "outline", "sticker", "retro", "marker"]
STYLE_INFO = {
    "hormozi": "Bold white words, active word in yellow, thick black outline, quick pop. 1-3 words at a time.",
    "mrbeast": "Huge colourful words with heavy outline and bounce, slight tilt. 1-2 words.",
    "behind": "Giant text placed behind the speaker (needs a person in frame; falls back to in front).",
    "podcast": "Clean two-line subtitle on a rounded dark box, active word highlighted.",
    "cinematic": "Letterbox bars, soft fade-in lines, elegant sand-coloured text.",
    "motion3d": "Extruded 3D words that swing into place.",
    "neon": "Glowing purple and magenta words with a white core, hot-magenta active word. 1-3 words.",
    "outline": "Dark petrol words with a thick white outline and soft shadow. Clean on busy footage.",
    "sticker": "Words on a white rounded sticker, ink text, active word in coral, tilted a little.",
    "retro": "Yellow words with a hard coral offset shadow (retro poster look).",
    "marker": "White words, the active word on a yellow highlighter box with dark text.",
    "numbers": "Numbers become giant counting figures with a label; the rest in a clean subtitle.",
}
_PUNCT_END = re.compile(r"[.!?؟،,:;…]$")


def clean_word(w: str) -> str:
    return re.sub(r"^[\"'«»()\[\]]+|[\"'«»()\[\]]+$", "", w.strip())


def chunk_words(words, max_words=3, max_chars=20, gap=0.45):
    """Group [{w,start,end}] into display chunks."""
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        txt = " ".join(words[j]["w"] for j in cur)
        nxt_gap = (words[i + 1]["start"] - w["end"]) if i + 1 < len(words) else 99
        brk = (len(cur) >= max_words or len(txt) >= max_chars or nxt_gap > gap or _PUNCT_END.search(w["w"]))
        if brk:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


class CaptionStyle:
    name = "base"
    max_words, max_chars = 3, 20
    hl_box = None   # None/"none" = off; else a brand colour name drawn as a box behind the active word

    def __init__(self, words, W, H, brand, matte=None, rtl=None):
        self.W, self.H, self.brand = W, H, brand
        self.s = W / 1080.0
        self.words = [dict(w=clean_word(w["w"]), start=w["start"], end=w["end"]) for w in words if clean_word(w["w"])]
        self.chunks = chunk_words(self.words, self.max_words, self.max_chars)
        self.matte = matte
        self.rtl = T.is_rtl(" ".join(w["w"] for w in self.words)) if rtl is None else rtl
        self.cache: dict = {}
        self.col = {k: hex2rgb(brand[k]) for k in ("ink", "petrol", "sand", "coral", "mint", "white", "yellow")}
        self.font_display = brand["font_display"]
        self.font_body = brand["font_body"]
        # time ranges: chunk visible from first word start (minus lead) until next chunk start or last end + hold
        self.ranges = []
        for ci, ch in enumerate(self.chunks):
            a = self.words[ch[0]]["start"]
            b = self.words[ch[-1]]["end"] + 0.12
            if ci + 1 < len(self.chunks):
                b = min(b + 0.25, self.words[self.chunks[ci + 1][0]]["start"])
            self.ranges.append((a, max(b, a + 0.2)))

    def locate(self, t):
        for ci, (a, b) in enumerate(self.ranges):
            if a <= t < b:
                ch = self.chunks[ci]
                act = ch[0]
                for wi in ch:
                    if self.words[wi]["start"] <= t:
                        act = wi
                return ci, act
        return None, None

    def draw(self, frame, t):
        ci, act = self.locate(t)
        if ci is None:
            return
        self.render(frame, t, ci, act)

    def pre(self, frame, t):  # style hooks that draw regardless of caption (letterbox)
        pass

    def render(self, frame, t, ci, act):  # pragma: no cover
        raise NotImplementedError

    def line(self, idxs, act, size, fills, stroke, shadow=None, font=None, hl_scale=1.0, gap=0.02):
        """Compose one row of words; fills(idx, is_active)->colour."""
        parts = []
        for wi in idxs:
            is_act = wi == act
            key = ("w", wi, is_act, size, stroke)
            if key not in self.cache:
                self.cache[key] = T.render_word(self.words[wi]["w"], font or self.font_display, size * (hl_scale if is_act else 1.0),
                                                fill=fills(wi, is_act), stroke=stroke, stroke_fill=self.col["ink"] if stroke else (0, 0, 0),
                                                shadow=shadow)
            parts.append(self.cache[key])
        if self.hl_box and self.hl_box != "none":
            parts = [self._boxed(pp, size) if wi == act else pp for pp, wi in zip(parts, idxs)]
        return T.hstack_rgba(parts, gap=int(size * gap), rtl=self.rtl)

    def _boxed(self, w, size):
        """Word image on a rounded highlight box (keyword box look)."""
        px, py = int(size * 0.16), int(size * 0.04)
        h, wd = w.shape[0] + 2 * py, w.shape[1] + 2 * px
        box = T.rounded_rect(wd, h, int(size * 0.22), self.col.get(self.hl_box, self.col["coral"]))
        T.alpha_over_rgba(box, w, px, py)
        return box


def pop(t, t0, dur=0.14, start=1.28):
    x = (t - t0) / dur
    if x >= 1:
        return 1.0
    return start + (1 - start) * ease_out_back(max(x, 0))


class Hormozi(CaptionStyle):
    name = "hormozi"
    max_words, max_chars = 3, 18

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        key = ("h", ci, act)
        if key not in self.cache:
            self.cache[key] = self.line(ch, act, int(98 * s), lambda i, a: self.col["yellow"] if a else self.col["white"],
                                        int(11 * s), shadow=(0, int(8 * s), int(5 * s), (0, 0, 0), 0.55))
        sc = pop(t, self.words[act]["start"])
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.64, sc)


class MrBeast(CaptionStyle):
    name = "mrbeast"
    max_words, max_chars = 2, 14

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        pal = [self.col["yellow"], self.col["white"], self.col["coral"], self.col["mint"]]
        key = ("m", ci, act)
        if key not in self.cache:
            self.cache[key] = self.line(ch, act, int(138 * s), lambda i, a: pal[i % 4], int(16 * s),
                                        shadow=(int(5 * s), int(11 * s), int(2 * s), (0, 0, 0), 0.9), hl_scale=1.0)
        w = self.words[act]
        sc = pop(t, w["start"], 0.2, 1.5)
        rot = (-3.5 if ci % 2 else 3.0) * (1 - 0.4 * ease_out_cubic((t - w["start"]) / 0.3))
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.60, sc, rot)


class Behind(CaptionStyle):
    name = "behind"
    max_words, max_chars = 2, 12

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        key = ("b", ci, act)
        if key not in self.cache:
            self.cache[key] = self.line(ch, act, int(250 * s), lambda i, a: self.col["coral"] if a else self.col["white"], 0,
                                        shadow=(0, 0, int(14 * s), (0, 0, 0), 0.25))
        layer = self.cache[key]
        if layer.shape[1] > self.W * 0.96:
            f = self.W * 0.96 / layer.shape[1]
            layer = cv2.resize(layer, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        sc = pop(t, self.words[act]["start"], 0.18, 1.15)
        orig = frame.copy() if self.matte is not None else None
        T.place_center(frame, layer, self.W / 2, self.H * 0.40, sc, 0, 1.0)
        if orig is not None:
            m = self.matte.mask(orig, t)
            m3 = m[..., None]
            frame[:] = (orig * m3 + frame * (1 - m3)).astype(np.uint8)


class Podcast(CaptionStyle):
    name = "podcast"
    max_words, max_chars = 7, 34

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        key = ("p", ci, act)
        if key not in self.cache:
            half = (len(ch) + 1) // 2 if len(ch) > 4 else len(ch)
            rows = [ch[:half], ch[half:]] if half < len(ch) else [ch]
            size = int(60 * s)
            imgs = []
            for r in rows:
                parts = []
                for wi in r:
                    a = wi == act
                    w = T.render_word(self.words[wi]["w"], self.font_body, size, fill=self.col["ink"] if a else self.col["white"], pad=int(size * 0.18))
                    if a:
                        bg = T.rounded_rect(w.shape[1] + 8, w.shape[0] - int(size * 0.1), int(size * 0.3), self.col["mint"])
                        canvas = np.zeros((w.shape[0], w.shape[1] + 8, 4), np.uint8)
                        T.alpha_over_rgba(canvas, bg, 0, int(size * 0.05))
                        T.alpha_over_rgba(canvas, w, 4, 0)
                        w = canvas
                    parts.append(w)
                imgs.append(T.hstack_rgba(parts, gap=int(size * 0.1), rtl=self.rtl))
            text = T.vstack_rgba(imgs, gap=int(size * 0.05))
            bw, bh = text.shape[1] + int(70 * s), text.shape[0] + int(40 * s)
            box = T.rounded_rect(bw, bh, int(34 * s), self.col["ink"], 205)
            T.alpha_over_rgba(box, text, (bw - text.shape[1]) // 2, (bh - text.shape[0]) // 2)
            self.cache[key] = box
        a, b = self.ranges[ci]
        op = min(1.0, (t - a) / 0.08)
        slide = (1 - ease_out_cubic((t - a) / 0.2)) * 24 * s
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.78 + slide, 1.0, 0, op)


class Cinematic(CaptionStyle):
    name = "cinematic"
    max_words, max_chars = 7, 32

    def pre(self, frame, t):
        bar = int(self.H * 0.085)
        frame[:bar] = 0
        frame[-bar:] = 0

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        key = ("c", ci)
        if key not in self.cache:
            half = (len(ch) + 1) // 2 if len(ch) > 4 else len(ch)
            rows = [ch[:half], ch[half:]] if half < len(ch) else [ch]
            size = int(54 * s)
            imgs = [T.hstack_rgba([T.render_word(self.words[wi]["w"], "NotoKufiArabic-Medium.ttf", size, fill=self.col["sand"], stroke=0,
                                                shadow=(0, int(3 * s), int(4 * s), (0, 0, 0), 0.8)) for wi in r],
                                  gap=int(size * 0.18), rtl=self.rtl) for r in rows]
            self.cache[key] = T.vstack_rgba(imgs, gap=int(size * 0.1))
        a, b = self.ranges[ci]
        op = min(1.0, (t - a) / 0.3, (b - t) / 0.25)
        sc = 1.0 + 0.03 * (t - a) / max(b - a, 0.1)
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.80, sc, 0, max(op, 0.0))


class Motion3D(CaptionStyle):
    name = "motion3d"
    max_words, max_chars = 2, 14

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        w = self.words[act]
        x = (t - w["start"]) / 0.35
        p = ease_out_back(min(max(x, 0), 1), 1.2)
        yaw = (1 - p) * 70 + 14 * np.sin(t * 2.2) * 0.5
        q = int(np.clip(round(yaw / 4) * 4, -80, 80))
        key = ("3", ci, act, q)
        if key not in self.cache:
            txt = " ".join(self.words[i]["w"] for i in ch)
            self.cache[key] = extrude_text(txt, int(150 * s), yaw=q, pitch=8, depth=int(30 * s), front=self.col["sand"], side=self.col["petrol"],
                                           font_name=self.font_display)
            if len(self.cache) > 80:
                for k in list(self.cache)[:30]:
                    del self.cache[k]
        layer = self.cache[key]
        if layer.shape[1] > self.W * 0.94:
            f = self.W * 0.94 / layer.shape[1]
            layer = cv2.resize(layer, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        T.place_center(frame, layer, self.W / 2, self.H * 0.62, 0.7 + 0.3 * p, 0, min(1.0, x * 3 + 0.2))


class Numbers(CaptionStyle):
    name = "numbers"
    max_words, max_chars = 5, 28

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        key = ("n", ci, act)
        if key not in self.cache:
            self.cache[key] = self.line(ch, act, int(76 * s), lambda i, a: self.col["mint"] if a else self.col["white"], int(8 * s),
                                        shadow=(0, int(6 * s), int(4 * s), (0, 0, 0), 0.5), font=self.font_body)
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.76, pop(t, self.words[act]["start"], 0.12, 1.15))
        for wi in ch:
            val = T.parse_number(self.words[wi]["w"])
            if val is None:
                continue
            a = self.words[wi]["start"]
            b = self.ranges[ci][1] + 0.5
            if not (a - 0.05 <= t < b):
                continue
            prog = ease_out_cubic((t - a) / 0.7)
            shown = val * prog
            txt = (f"{shown:.1f}" if val != int(val) and prog < 1 else (f"{val:g}" if prog >= 1 else f"{int(shown)}"))
            if "%" in self.words[wi]["w"] or "٪" in self.words[wi]["w"]:
                txt += "%"
            if self.rtl:
                txt = T.to_arabic_digits(txt) if False else txt
            k = ("num", txt, int(s * 100))
            if k not in self.cache:
                if len(self.cache) > 400:
                    self.cache.clear()
                self.cache[k] = T.render_word(txt, self.font_display, int(300 * s), fill=self.col["sand"], stroke=int(14 * s),
                                              stroke_fill=self.col["ink"], shadow=(0, int(14 * s), int(8 * s), (0, 0, 0), 0.6))
            layer = self.cache[k]
            if layer.shape[1] > self.W * 0.94:
                f = self.W * 0.94 / layer.shape[1]
                layer = cv2.resize(layer, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            sc = 0.85 + 0.15 * ease_out_back((t - a) / 0.25)
            op = min(1.0, (t - a + 0.05) / 0.1, (b - t) / 0.2)
            T.place_center(frame, layer, self.W / 2, self.H * 0.40, sc, 0, max(op, 0))
            break


class Neon(CaptionStyle):
    """Glowing purple/magenta words, white core, active word in hot magenta. Style study of Arabic creator reels."""
    name = "neon"
    max_words, max_chars = 3, 16

    def _glow(self, img, rgb, radius, gain):
        pad = int(radius * 3)
        h, w = img.shape[:2]
        big = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
        a = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
        a[pad:pad + h, pad:pad + w] = img[..., 3] / 255.0
        g1 = cv2.GaussianBlur(a, (0, 0), radius)
        g2 = cv2.GaussianBlur(a, (0, 0), radius * 0.35)
        ga = np.clip(g1 * gain * 1.2 + g2 * gain * 0.8, 0, 1)
        big[..., :3] = rgb
        big[..., 3] = (ga * 255).astype(np.uint8)
        T.alpha_over_rgba(big, img, pad, pad)
        return big

    def render(self, frame, t, ci, act):
        s = self.s
        ch = self.chunks[ci]
        key = ("n", ci, act)
        if key not in self.cache:
            hot, soft = (255, 61, 242), (170, 90, 255)
            core = self.line(ch, act, int(96 * s), lambda i, a: hot if a else (255, 255, 255), 0, gap=0.16)
            self.cache[key] = self._glow(core, soft, 14 * s, 1.5)
        sc = pop(t, self.words[act]["start"], 0.16, 1.18)
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.64, sc)


class Outline(CaptionStyle):
    name = "outline"
    max_words, max_chars = 3, 18

    def render(self, frame, t, ci, act):
        s = self.s
        key = ("o", ci, act)
        if key not in self.cache:
            self.cache[key] = self.line(self.chunks[ci], act, int(96 * s), lambda i, a: self.col["coral"] if a else self.col["petrol"],
                                        int(14 * s), shadow=(0, int(7 * s), int(6 * s), (0, 0, 0), 0.4))
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.64, pop(t, self.words[act]["start"], 0.14, 1.2))


class Sticker(CaptionStyle):
    name = "sticker"
    max_words, max_chars = 3, 18

    def render(self, frame, t, ci, act):
        s = self.s
        key = ("s", ci, act)
        if key not in self.cache:
            row = self.line(self.chunks[ci], act, int(84 * s), lambda i, a: self.col["coral"] if a else self.col["ink"], 0, gap=0.1)
            bw, bh = row.shape[1] + int(60 * s), row.shape[0] + int(26 * s)
            box = T.rounded_rect(bw, bh, int(30 * s), (255, 255, 255))
            T.alpha_over_rgba(box, row, (bw - row.shape[1]) // 2, (bh - row.shape[0]) // 2)
            self.cache[key] = box
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.64, pop(t, self.words[act]["start"], 0.16, 1.15), -2.5)


class Retro(CaptionStyle):
    name = "retro"
    max_words, max_chars = 3, 16

    def render(self, frame, t, ci, act):
        s = self.s
        key = ("r", ci, act)
        if key not in self.cache:
            self.cache[key] = self.line(self.chunks[ci], act, int(100 * s), lambda i, a: self.col["white"] if a else self.col["yellow"],
                                        int(6 * s), shadow=(int(9 * s), int(9 * s), 0, self.col["coral"], 1.0))
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.64, pop(t, self.words[act]["start"], 0.14, 1.2))


class Marker(CaptionStyle):
    name = "marker"
    max_words, max_chars = 3, 18
    hl_box = "yellow"

    def render(self, frame, t, ci, act):
        s = self.s
        key = ("k", ci, act, self.hl_box)
        if key not in self.cache:
            self.cache[key] = self.line(self.chunks[ci], act, int(92 * s), lambda i, a: self.col["ink"] if a else self.col["white"],
                                        int(8 * s) if False else 0, shadow=(0, int(6 * s), int(8 * s), (0, 0, 0), 0.7))
        T.place_center(frame, self.cache[key], self.W / 2, self.H * 0.64, pop(t, self.words[act]["start"], 0.14, 1.15))


_REG = {c.name: c for c in (Hormozi, MrBeast, Behind, Podcast, Cinematic, Motion3D, Numbers, Neon, Outline, Sticker, Retro, Marker)}


class LookStyle(CaptionStyle):
    """Generic writing look driven by a textlib.LOOKS spec (font, colours, outline, gradient, glow, pill...)."""
    spec: dict = {}

    def _c(self, v):
        if v is None:
            return None
        return self.col[v] if v in self.col else hex2rgb(v)

    @property
    def anim_fill(self):
        return self._c(self.spec.get("active", "coral"))

    @staticmethod
    def _lay(rgb, alpha):
        h, w = alpha.shape
        out = np.zeros((h, w, 4), np.uint8)
        out[..., :3] = np.asarray(rgb, np.uint8) if np.ndim(rgb) == 1 else np.clip(rgb, 0, 255).astype(np.uint8)
        out[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
        return out

    def _wimg(self, txt, act):
        sp, s = self.spec, self.s
        size = int(sp.get("size", 100) * s)
        glow = sp.get("glow")
        gr = glow[2] * s if glow else 0
        P = int(size * 0.2 + gr * 2.2 + (size * 0.1 if sp.get("hard_shadow") else 0))
        font = sp["font"]
        F = T.render_word(txt, font, size, fill=(255, 255, 255), stroke=0, pad=P)
        sw = int(sp.get("stroke", 0) * s)
        hw = int(sp.get("hollow", 0) * s)
        S = None
        if sw or hw:
            w_ = max(sw, hw)
            S = T.render_word(txt, font, size, fill=(255, 255, 255), stroke=w_, stroke_fill=(255, 255, 255), pad=P)
        base = S if S is not None else F
        H_, W_ = base.shape[:2]
        if F.shape[:2] != (H_, W_):                      # centre the fill on the (larger) stroke canvas
            canvas = np.zeros((H_, W_, 4), np.uint8)
            T.alpha_over_rgba(canvas, F, (W_ - F.shape[1]) // 2, (H_ - F.shape[0]) // 2)
            F = canvas
        aF = F[..., 3] / 255.0
        aS = S[..., 3] / 255.0 if S is not None else aF
        col = self._c(sp.get("active")) if act else self._c(sp.get("fill", "white"))
        out = np.zeros((H_, W_, 4), np.uint8)
        # shadow layers
        sil = np.maximum(aF, aS)
        hs = sp.get("hard_shadow")
        if hs:
            hc, fr = self._c(hs[0]), hs[1]
            n = 6
            for k in range(n, 0, -1):
                off = int(size * fr * k / n)
                T.alpha_over_rgba(out, self._lay(hc, np.roll(np.roll(sil, off, 0), off, 1)), 0, 0)
        elif sp.get("shadow"):
            a = cv2.GaussianBlur(np.roll(sil, int(size * 0.06), 0).astype(np.float32), (0, 0), max(1.0, size * 0.04)) * sp["shadow"]
            T.alpha_over_rgba(out, self._lay((0, 0, 0), a), 0, 0)
        if glow:
            gc, gain = self._c(glow[0]), glow[1]
            g1 = cv2.GaussianBlur(aF.astype(np.float32), (0, 0), gr)
            g2 = cv2.GaussianBlur(aF.astype(np.float32), (0, 0), gr * 0.35)
            T.alpha_over_rgba(out, self._lay(gc, np.clip(g1 * gain * 1.2 + g2 * gain * 0.8, 0, 1)), 0, 0)
        if sw and not hw:
            T.alpha_over_rgba(out, self._lay(self._c(sp.get("stroke_col", "ink")), aS), 0, 0)
        if hw:
            ring = np.clip(aS - aF, 0, 1)
            T.alpha_over_rgba(out, self._lay(col, ring), 0, 0)
        else:
            if sp.get("grad") and not act:
                ys = np.nonzero((aF > 0.1).any(1))[0]
                y0, y1 = (ys.min(), ys.max()) if len(ys) else (0, H_ - 1)
                t_ = np.clip((np.arange(H_) - y0) / max(y1 - y0, 1), 0, 1)[:, None, None]
                c0, c1 = np.array(self._c(sp["grad"][0]), np.float32), np.array(self._c(sp["grad"][1]), np.float32)
                rgb = c0 * (1 - t_) + c1 * t_
                rgb = np.broadcast_to(rgb, (H_, W_, 3))
            else:
                rgb = col
            T.alpha_over_rgba(out, self._lay(rgb, aF), 0, 0)
        return out

    def render(self, frame, t, ci, act):
        sp, s = self.spec, self.s
        key = ("L", ci, act)
        if key not in self.cache:
            ch = self.chunks[ci]
            imgs = []
            for wi in ch:
                k2 = ("w", self.words[wi]["w"], wi == act)
                if k2 not in self.cache:
                    self.cache[k2] = self._wimg(self.words[wi]["w"], wi == act)
                imgs.append(self.cache[k2])
            size = int(sp.get("size", 100) * s)
            P = imgs[0].shape[0] * 0 + int(size * 0.2)
            gap = int(size * sp.get("gap", 0.2)) - 2 * P
            row = T.hstack_rgba(imgs, gap=gap, rtl=self.rtl)
            if sp.get("pill"):
                pc, pa = sp["pill"]
                px, py = int(size * 0.35), int(size * 0.1)
                bw, bh = row.shape[1] + 2 * px, row.shape[0] + 2 * py
                box = T.rounded_rect(bw, bh, int(min(bw, bh) * sp.get("pill_r", 0.32)), self._c(pc), pa)
                T.alpha_over_rgba(box, row, px, py)
                row = box
            self.cache[key] = row
        w = self.words[act]
        T.place_center(frame, self.cache[key], self.W / 2, self.H * sp.get("y", 0.64), pop(t, w["start"], 0.14, 1.12))


def _register_looks():
    from . import textlib
    for n, sp in textlib.LOOKS.items():
        _REG[n] = type(n.title().replace("_", ""), (LookStyle,), dict(name=n, spec=sp, max_words=sp.get("max_words", 3), max_chars=sp.get("max_chars", 18)))
        STYLE_INFO[n] = sp["desc"]
        if n not in STYLES:
            STYLES.append(n)


_register_looks()


def make_style(name, words, W, H, brand, matte=None):
    if name not in _REG:
        raise ValueError(f"unknown caption style '{name}'. Choose from: {', '.join(STYLES)}")
    return _REG[name](words, W, H, brand, matte)
