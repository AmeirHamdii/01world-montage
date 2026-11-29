"""Text library: writing looks (data) and text animations (layer functions). Optional, nothing is on by default.

A look is a dict read by captions.LookStyle. An animation takes the caption layer (float RGB + alpha) and the
time since the block appeared, and returns the changed layer plus transform deltas that CaptionPlacer applies.
Everything here is our own code. Fonts are OFL (see fonts/LICENSE-OFL.txt)."""
from __future__ import annotations
import math
import numpy as np
import cv2

SAMPLE = {"ar": "أهلاً بيكم في الفيديو", "en": "Build it right"}

# ---------------------------------------------------------------- looks
# font: file in fonts/, size: px at 1080 wide, fill/active: brand colour name or hex, grad: (top, bottom) colours
LOOKS = {
    "kufi_bold":   dict(tags=["arabic", "bold", "display"], desc="Heavy Kufi, white with coral active word, dark outline", font="NotoKufiArabic-Black.ttf", size=100, fill="white", active="coral", stroke=10, stroke_col="ink", shadow=0.5),
    "calligraphy": dict(tags=["arabic", "calligraphy", "elegant"], desc="Ruqaa calligraphy feel, sand with mint active word, soft shadow", font="ArefRuqaa-Bold.ttf", size=118, fill="sand", active="mint", shadow=0.7, gap=0.1),
    "naskh_classic": dict(tags=["arabic", "classic", "elegant"], desc="Classic Naskh (Amiri), white with golden active word", font="Amiri-Bold.ttf", size=104, fill="white", active="#F5C542", stroke=4, stroke_col="ink", shadow=0.6),
    "lalezar":     dict(tags=["arabic", "bold", "display", "poster"], desc="Chunky Lalezar display, yellow with hard coral shadow", font="Lalezar-Regular.ttf", size=124, fill="yellow", active="white", hard_shadow=("coral", 0.075), stroke=5, stroke_col="ink"),
    "tajawal_black": dict(tags=["arabic", "bold", "clean"], desc="Tajawal Black, white with petrol outline, mint active word", font="Tajawal-Black.ttf", size=108, fill="white", active="mint", stroke=11, stroke_col="petrol", shadow=0.5),
    "handwrite":   dict(tags=["arabic", "handwriting", "casual"], desc="Katibeh handwriting feel, white, big and relaxed", font="Katibeh-Regular.ttf", size=150, fill="white", active="yellow", shadow=0.8, gap=0.06),
    "rakkas_pop":  dict(tags=["arabic", "playful", "display"], desc="Rakkas playful display, mint with dark outline", font="Rakkas-Regular.ttf", size=116, fill="mint", active="yellow", stroke=8, stroke_col="ink", shadow=0.5),
    "sunset":      dict(tags=["arabic", "gradient", "bold"], desc="Kufi Black with coral to yellow vertical gradient", font="NotoKufiArabic-Black.ttf", size=100, fill=None, grad=("#FFD43B", "#FF6B5B"), active="white", shadow=0.7),
    "ocean":       dict(tags=["arabic", "gradient", "cool"], desc="Tajawal ExtraBold with white to mint gradient", font="Tajawal-ExtraBold.ttf", size=108, fill=None, grad=("#FFFFFF", "#7FE3C4"), active="yellow", shadow=0.7),
    "glow_mint":   dict(tags=["arabic", "glow", "neon"], desc="Kufi with a soft mint glow", font="NotoKufiArabic-Bold.ttf", size=100, fill="white", active="mint", glow=("mint", 1.5, 14)),
    "glow_gold":   dict(tags=["arabic", "glow", "elegant"], desc="Amiri with a warm golden glow", font="Amiri-Bold.ttf", size=108, fill="#FFF3C4", active="#FFC83D", glow=("#FFB020", 1.3, 12)),
    "outline_ar":  dict(tags=["arabic", "outlined", "clean"], desc="Hollow outlined Kufi, letters stay connected", font="NotoKufiArabic-Black.ttf", size=104, fill="white", active="yellow", hollow=7, shadow=0.35),
    "block_shadow": dict(tags=["arabic", "bold", "3d", "poster"], desc="Tajawal Black with a deep block shadow, 3D poster feel", font="Tajawal-Black.ttf", size=112, fill="white", active="yellow", hard_shadow=("ink", 0.09), stroke=0),
    "clean_pill":  dict(tags=["arabic", "clean", "subtitle"], desc="Harmattan on a dark rounded pill, mint active word", font="Harmattan-Bold.ttf", size=84, fill="white", active="mint", pill=("ink", 205), max_words=5, max_chars=30),
    "scheherazade": dict(tags=["arabic", "classic", "subtitle"], desc="Scheherazade on a dark pill, sand text", font="ScheherazadeNew-Bold.ttf", size=88, fill="sand", active="white", pill=("petrol", 225), max_words=5, max_chars=30),
    "label":       dict(tags=["arabic", "bold", "box"], desc="White Tajawal on a solid coral label", font="Tajawal-Black.ttf", size=92, fill="white", active="yellow", pill=("coral", 255), pill_r=0.18, max_words=3, max_chars=20),
    "ink_on_sand": dict(tags=["arabic", "clean", "box"], desc="Dark Kufi on a sand label, coral active word", font="NotoKufiArabic-Black.ttf", size=86, fill="ink", active="coral", pill=("sand", 255), pill_r=0.2, max_words=3, max_chars=20),
}

# ---------------------------------------------------------------- animations
def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def _bounce(x):
    x = min(max(x, 0.0), 1.0)
    n1, d1 = 7.5625, 2.75
    if x < 1 / d1:
        return n1 * x * x
    if x < 2 / d1:
        x -= 1.5 / d1; return n1 * x * x + 0.75
    if x < 2.5 / d1:
        x -= 2.25 / d1; return n1 * x * x + 0.9375
    x -= 2.625 / d1; return n1 * x * x + 0.984375


def _cols(a):
    xs = np.nonzero((a > 0.04).any(0))[0]
    return (int(xs.min()), int(xs.max())) if len(xs) else (0, a.shape[1] - 1)


def _reveal(rgb, a, frac, rtl, soft=24):
    """Hide everything beyond `frac` of the caption width, from the reading start."""
    x0, x1 = _cols(a)
    w = max(x1 - x0, 1)
    xs = np.arange(a.shape[1], dtype=np.float32)
    pos = (x1 - xs) / w if rtl else (xs - x0) / w
    m = np.clip((frac - pos) * w / soft + 0.5, 0, 1)
    return rgb, a * m[None, :]


def _remap_wave(rgb, a, q, amp, wl, speed):
    h, w = a.shape
    xs = np.arange(w, dtype=np.float32)
    dy = amp * np.sin(xs / wl * 2 * math.pi - q * speed)
    my = (np.arange(h, dtype=np.float32)[:, None] + dy[None, :]).astype(np.float32)
    mx = np.tile(xs[None, :], (h, 1)).astype(np.float32)
    return (cv2.remap(rgb.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=0),
            cv2.remap(a.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=0))


def _shift(x, sh):
    """Shift columns by sh pixels with zero fill (no wrap-around)."""
    out = np.zeros_like(x)
    if sh >= 0:
        out[:, sh:] = x[:, :x.shape[1] - sh] if sh else x
    else:
        out[:, :sh] = x[:, -sh:]
    return out


def _rand(t, k):
    return (math.sin(t * 91.7 + k * 12.9898) * 43758.5453) % 1.0


class Ctx:
    """What an animation may need: reading direction, block progress, brand colours, word share of the width."""
    def __init__(self, rtl, q, dur, prog, nwords, active, fill_rgb, W, H):
        self.rtl, self.q, self.dur, self.prog, self.nwords, self.active, self.fill_rgb, self.W, self.H = rtl, q, dur, prog, nwords, active, fill_rgb, W, H


def _id(rgb, a, c):
    return rgb, a, dict()


def a_fade(rgb, a, c):
    return rgb, a, dict(op=_ease(c.q / c.dur))


def a_typewriter(rgb, a, c):
    n = max(c.nwords * 3, 6)
    f = math.floor(_ease(c.q / (c.dur * 2.2)) * n) / n if c.q < c.dur * 2.2 else 1.0
    r, aa = _reveal(rgb, a, f + (0.0 if f >= 1 else 0.001), c.rtl, soft=3)
    return r, aa, dict()


def a_wipe(rgb, a, c):
    r, aa = _reveal(rgb, a, _ease(c.q / (c.dur * 1.6)) * 1.02, c.rtl, soft=40)
    return r, aa, dict()


def a_word_by_word(rgb, a, c):
    n = max(c.nwords, 1)
    f = min((c.active + 1) / n, 1.0)
    r, aa = _reveal(rgb, a, f, c.rtl, soft=6)
    return r, aa, dict()


def a_circle(rgb, a, c):
    h, w = a.shape
    x0, x1 = _cols(a)
    cx = (x0 + x1) / 2
    R = (max(x1 - x0, 1) / 2 + h) * _ease(c.q / (c.dur * 1.6))
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    cy = np.nonzero((a > 0.04).any(1))[0]
    cyv = (cy.min() + cy.max()) / 2 if len(cy) else h / 2
    d = np.sqrt(((xs - cx) / 1.0) ** 2 + ((ys - cyv) * 3.0) ** 2)
    m = np.clip((R - d) / 30.0 + 0.5, 0, 1)
    return rgb, a * m, dict()


def _slide(dx, dy):
    def f(rgb, a, c):
        p = _ease(c.q / c.dur)
        return rgb, a, dict(dx=dx * (1 - p) * c.W, dy=dy * (1 - p) * c.H, op=min(1.0, p * 2.5))
    return f


def a_bounce(rgb, a, c):
    p = c.q / (c.dur * 2.0)
    y = (1 - _bounce(p)) * -0.14 * c.H if p < 1 else 0
    return rgb, a, dict(dy=y, op=min(1.0, c.q / 0.06))


def a_drop(rgb, a, c):
    p = c.q / (c.dur * 2.0)
    return rgb, a, dict(dy=(1 - _bounce(p)) * -0.3 * c.H if p < 1 else 0, op=min(1.0, c.q / 0.05))


def a_elastic(rgb, a, c):
    p = min(c.q / (c.dur * 3.0), 1.0)
    s = 1 - math.exp(-p * 6.0) * math.cos(p * 14.0) if p < 1 else 1.0
    s = max(s, 0.05)
    return rgb, a, dict(sx=s, sy=s, op=min(1.0, c.q / 0.04))


def a_wave(rgb, a, c):
    ys_ = np.nonzero((a > 0.04).any(1))[0]
    th = (ys_.max() - ys_.min()) if len(ys_) else a.shape[0]
    x0_, x1_ = _cols(a)
    rgb2, a2 = _remap_wave(rgb, a, c.q, amp=0.17 * th, wl=max(x1_ - x0_, 60) / 2.4, speed=6.0)
    return rgb2, a2 * min(1.0, c.q / 0.08), dict()


def a_shake(rgb, a, c):
    k = max(0.0, 1 - c.q / (c.dur * 3))
    t = round(c.q * 30)
    return rgb, a, dict(dx=(_rand(t, 1) - .5) * 0.03 * c.W * k, dy=(_rand(t, 2) - .5) * 0.012 * c.H * k, op=min(1.0, c.q / 0.05))


def a_glitch(rgb, a, c):
    t = round(c.q * 24)
    active = c.q < c.dur * 2.5 or _rand(t // 6, 7) > 0.82
    if not active:
        return rgb, a, dict()
    h, w = a.shape
    off = max(2, int(w * 0.012 * (1 + 2 * _rand(t, 3))))
    out = np.zeros_like(rgb); ao = np.zeros_like(a)
    for ch, s in ((0, -off), (1, 0), (2, off)):           # RGB split
        out[..., ch] = np.roll(rgb[..., ch], s, 1)
    ao = np.maximum(np.roll(a, -off, 1), np.maximum(a, np.roll(a, off, 1)))
    for k in range(3):                                      # slice shifts
        y0 = int(_rand(t, 10 + k) * h * 0.8); hh = max(3, int(h * (0.05 + 0.1 * _rand(t, 20 + k))))
        sh = int((_rand(t, 30 + k) - .5) * w * 0.08)
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], sh, 1); ao[y0:y0 + hh] = np.roll(ao[y0:y0 + hh], sh, 1)
    return out, ao, dict(op=min(1.0, c.q / 0.04))


def a_flip(rgb, a, c):
    p = _ease(c.q / (c.dur * 1.6))
    return rgb, a, dict(sx=max(abs(math.cos((1 - p) * math.pi / 2)), 0.02), op=min(1.0, p * 3))


def a_split(rgb, a, c):
    p = _ease(c.q / (c.dur * 1.4))
    h, w = a.shape
    ys_ = np.nonzero((a > 0.04).any(1))[0]
    half = int((ys_.min() + ys_.max()) // 2) if len(ys_) else h // 2
    sh = int((1 - p) * w * 0.5)
    out, ao = rgb.copy(), a.copy()
    out[:half] = _shift(rgb[:half], -sh); ao[:half] = _shift(a[:half], -sh)
    out[half:] = _shift(rgb[half:], sh); ao[half:] = _shift(a[half:], sh)
    return out, ao * min(1.0, p * 3), dict()


def a_pulse(rgb, a, c):
    s = 1 + 0.045 * math.sin(c.q * 7.0)
    return rgb, a, dict(sx=s, sy=s, op=min(1.0, c.q / 0.08))


def a_spin_in(rgb, a, c):
    p = _ease(c.q / (c.dur * 1.5))
    return rgb, a, dict(ang=(1 - p) * -35.0, sx=0.4 + 0.6 * p, sy=0.4 + 0.6 * p, op=min(1.0, p * 3))


def a_karaoke(rgb, a, c):
    """Colour sweep across the block while it is spoken (fill colour = the active colour of the look)."""
    r, _ = _reveal(rgb, a, 0, c.rtl)
    h, w = a.shape
    x0, x1 = _cols(a)
    ww = max(x1 - x0, 1)
    xs = np.arange(w, dtype=np.float32)
    pos = (x1 - xs) / ww if c.rtl else (xs - x0) / ww
    m = np.clip((c.prog - pos) * ww / 18 + 0.5, 0, 1)[None, :, None]
    col = np.array(c.fill_rgb, np.float32)[None, None, :]
    lum = rgb.mean(2, keepdims=True)
    w = m * np.clip((lum - 90) / 60.0, 0, 1)          # recolour the fill only, keep dark outlines
    return rgb * (1 - w) + col * w, a, dict()


ANIMS = {
    "fade":        (a_fade, ["basic", "soft"], "Fade in"),
    "typewriter":  (a_typewriter, ["reveal", "text"], "Letters appear one after another in reading direction"),
    "word_by_word": (a_word_by_word, ["reveal", "words"], "Words appear one at a time as they are spoken"),
    "wipe":        (a_wipe, ["reveal", "mask"], "Soft wipe reveal in reading direction"),
    "circle":      (a_circle, ["reveal", "mask"], "Round reveal from the centre"),
    "slide_left":  (_slide(-0.5, 0), ["slide"], "Slides in from the left"),
    "slide_right": (_slide(0.5, 0), ["slide"], "Slides in from the right"),
    "slide_up":    (_slide(0, 0.12), ["slide"], "Slides up from below"),
    "slide_down":  (_slide(0, -0.12), ["slide"], "Slides down from above"),
    "bounce":      (a_bounce, ["energy"], "Falls and bounces into place"),
    "drop":        (a_drop, ["energy"], "Drops from the top with a bounce"),
    "elastic":     (a_elastic, ["energy"], "Rubber-band scale in"),
    "wave":        (a_wave, ["loop", "energy"], "Letters ride a travelling wave"),
    "shake":       (a_shake, ["energy"], "Quick shake that settles"),
    "glitch":      (a_glitch, ["digital", "energy"], "RGB split and slice glitch, random bursts"),
    "flip":        (a_flip, ["3d"], "Flips in like a card"),
    "split":       (a_split, ["mask"], "Top and bottom halves slide in from opposite sides"),
    "pulse":       (a_pulse, ["loop"], "Gentle breathing scale"),
    "spin_in":     (a_spin_in, ["energy"], "Spins and scales in"),
    "karaoke":     (a_karaoke, ["words", "loop"], "Colour fill sweeps across while spoken"),
}


# ---------------------------------------------------------------- catalog and thumbnails
CORE_TAGS = {"hormozi": ["english", "arabic", "bold"], "mrbeast": ["bold", "playful"], "behind": ["depth", "display"],
             "podcast": ["subtitle", "box", "clean"], "cinematic": ["elegant", "subtitle"], "motion3d": ["3d", "display"],
             "numbers": ["numbers", "display"], "neon": ["glow", "neon"], "outline": ["outlined", "clean"],
             "sticker": ["box", "playful"], "retro": ["poster", "bold"], "marker": ["highlight", "clean"]}
AR_NAMES = {
    "kufi_bold": "كوفي ثقيل", "calligraphy": "خط رقعة", "naskh_classic": "نسخ كلاسيك", "lalezar": "لاله زار", "tajawal_black": "تجوال أسود",
    "handwrite": "خط يد", "rakkas_pop": "رقّاص", "sunset": "غروب متدرج", "ocean": "محيط متدرج", "glow_mint": "توهج نعناعي",
    "glow_gold": "توهج ذهبي", "outline_ar": "حدود مفرغة", "block_shadow": "ظل مجسم", "clean_pill": "كبسولة نظيفة", "scheherazade": "شهرزاد",
    "label": "لافتة", "ink_on_sand": "حبر على رمل", "hormozi": "هورموزي", "mrbeast": "مستر بيست", "behind": "ورا الشخص", "podcast": "بودكاست",
    "cinematic": "سينمائي", "motion3d": "ثلاثي الأبعاد", "numbers": "أرقام", "neon": "نيون", "outline": "حدود", "sticker": "ستيكر",
    "retro": "ريترو", "marker": "ماركر", "fade": "ظهور تدريجي", "typewriter": "آلة كاتبة", "word_by_word": "كلمة كلمة", "wipe": "مسح",
    "circle": "دائرة", "slide_left": "انزلاق من الشمال", "slide_right": "انزلاق من اليمين", "slide_up": "انزلاق لفوق", "slide_down": "انزلاق لتحت",
    "bounce": "ارتداد", "drop": "سقوط", "elastic": "مطاطي", "wave": "موجة", "shake": "اهتزاز", "glitch": "جلتش", "flip": "قلب", "split": "انقسام",
    "pulse": "نبض", "spin_in": "دوران", "karaoke": "كاريوكي",
}


def catalog():
    from . import captions
    items = []
    for n in captions.STYLES:
        sp = LOOKS.get(n)
        items.append(dict(kind="style", id=n, name_ar=AR_NAMES.get(n, n), tags=(sp["tags"] if sp else CORE_TAGS.get(n, [])) + ["style"], desc=captions.STYLE_INFO.get(n, ""), desc_ar=AR_DESC.get(n, ""), font=(sp or {}).get("font")))
    for n, (_, tags, desc) in ANIMS.items():
        items.append(dict(kind="anim", id=n, name_ar=AR_NAMES.get(n, n), tags=tags + ["animation"], desc=desc, desc_ar=AR_DESC.get(n, "")))
    return items


_THUMBS: dict = {}


def thumb_png(kind, ident, lang="ar", size=(300, 120)):
    """PNG thumbnail. Styles: one still. Animations: a 6-frame strip (the editor plays it with CSS steps)."""
    key = (kind, ident, lang, size)
    if key in _THUMBS:
        return _THUMBS[key]
    from . import captions
    from .captext import CaptionPlacer
    from .common import load_brand
    br = load_brand()
    W, H = 540, 960
    y0 = np.linspace(0, 1, H)[:, None, None]
    c0, c1 = np.array((20, 70, 82), np.float32), np.array((9, 40, 48), np.float32)
    bg = np.broadcast_to(c0 * (1 - y0) + c1 * y0, (H, W, 3)).astype(np.uint8)
    words = [{"w": w, "start": i * 0.4, "end": i * 0.4 + 0.4} for i, w in enumerate(SAMPLE[lang].split())]
    times = [0.04, 0.12, 0.22, 0.4, 0.8, 1.2] if kind == "anim" else [0.5]
    sty = ident if kind == "style" else "kufi_bold"
    frames = []
    for t in times:
        f = bg.copy()
        st = captions.make_style(sty, words, W, H, br, None)
        pl = CaptionPlacer(st, W, H, anim=ident if kind == "anim" else "none")
        if kind == "anim":
            pl = CaptionPlacer(st, W, H, y=0.5, anim=ident)
        pl.draw(f, t)
        frames.append(f)
    diff = np.zeros((H, W), bool)
    for f in frames:
        diff |= (np.abs(f.astype(int) - bg.astype(int)).sum(2) > 24)
    ys, xs = np.nonzero(diff)
    if len(xs) == 0:
        raise ValueError(f"{ident}: nothing was drawn")
    tw, th = size
    pad = 14
    x0, x1, y0, y1 = max(xs.min() - pad, 0), min(xs.max() + pad, W), max(ys.min() - pad, 0), min(ys.max() + pad, H)
    if (x1 - x0) / max(y1 - y0, 1) < tw / th:                      # widen to the thumbnail aspect
        cx, w2 = (x0 + x1) / 2, (y1 - y0) * tw / th
        x0, x1 = int(max(cx - w2 / 2, 0)), int(min(cx + w2 / 2, W))
    else:
        cy, h2 = (y0 + y1) / 2, (x1 - x0) * th / tw
        y0, y1 = int(max(cy - h2 / 2, 0)), int(min(cy + h2 / 2, H))
    out = [cv2.resize(f[y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA) for f in frames]
    img = np.hstack(out)
    ok, buf = cv2.imencode(".png", img[:, :, ::-1])
    _THUMBS[key] = buf.tobytes()
    return _THUMBS[key]


AR_DESC = {
    "hormozi": "كلمات بيضاء تقيلة والكلمة الشغالة صفراء بحدود سودا وحركة بوب سريعة.",
    "mrbeast": "كلمات ضخمة ملونة بحدود تقيلة وارتداد وميل خفيف.",
    "behind": "نص عملاق ورا المتحدث (محتاج شخص في الكادر وإلا بيطلع قدامه).",
    "podcast": "ترجمة نظيفة على صندوق غامق مدور والكلمة الشغالة متلونة.",
    "cinematic": "شريطين سينمائي ونص رملي أنيق بيظهر بنعومة.",
    "motion3d": "كلمات مجسمة بتتأرجح لمكانها.",
    "neon": "كلمات بنفسجي ووردي متوهجة والكلمة الشغالة وردي فاقع.",
    "numbers": "الأرقام بتبقى أرقام عملاقة بتعد، وباقي الكلام ترجمة نظيفة.",
    "outline": "كلمات بترولي غامق بحد أبيض سميك وظل ناعم.",
    "sticker": "كلمات على ستيكر أبيض مدور وحبر غامق والكلمة الشغالة مرجانية، بميل خفيف.",
    "retro": "كلمات صفراء بظل مرجاني حاد (شكل بوستر ريترو).",
    "marker": "كلمات بيضاء والكلمة الشغالة على صندوق ماركر أصفر.",
    "kufi_bold": "كوفي تقيل أبيض والكلمة الشغالة مرجانية بحد غامق.",
    "calligraphy": "إحساس خط الرقعة، رملي والكلمة الشغالة نعناعي بظل ناعم.",
    "naskh_classic": "نسخ كلاسيك (أميري) أبيض والكلمة الشغالة ذهبية.",
    "lalezar": "لاله زار تقيل أصفر بظل مرجاني حاد.",
    "tajawal_black": "تجوال أسود أبيض بحد بترولي والكلمة الشغالة نعناعي.",
    "handwrite": "إحساس خط اليد (كتيبة)، أبيض كبير ومريح.",
    "rakkas_pop": "رقّاص مرح نعناعي بحد غامق.",
    "sunset": "كوفي أسود بتدرج أصفر لمرجاني رأسي.",
    "ocean": "تجوال إكسترا بولد بتدرج أبيض لنعناعي.",
    "glow_mint": "كوفي بتوهج نعناعي ناعم.",
    "glow_gold": "أميري بتوهج ذهبي دافي.",
    "outline_ar": "كوفي بحدود مفرغة والحروف فاضلة متصلة.",
    "block_shadow": "تجوال أسود بظل مجسم عميق، شكل بوستر ثلاثي الأبعاد.",
    "clean_pill": "هارماتان على كبسولة غامقة والكلمة الشغالة نعناعي.",
    "scheherazade": "شهرزاد على كبسولة غامقة بنص رملي.",
    "label": "تجوال أبيض على لافتة مرجانية.",
    "ink_on_sand": "كوفي غامق على لافتة رملية والكلمة الشغالة مرجانية.",
    "fade": "ظهور تدريجي.", "typewriter": "الحروف بتظهر واحد ورا التاني في اتجاه القراءة.",
    "word_by_word": "الكلمات بتظهر كلمة كلمة مع الكلام.", "wipe": "كشف بمسح ناعم في اتجاه القراءة.",
    "circle": "كشف دائري من المنتصف.", "slide_left": "بينزلق من الشمال.", "slide_right": "بينزلق من اليمين.",
    "slide_up": "بينزلق لفوق من تحت.", "slide_down": "بينزلق لتحت من فوق.", "bounce": "بيقع ويرتد لمكانه.",
    "drop": "بينزل من فوق بارتداد.", "elastic": "تكبير مطاطي.", "wave": "الحروف بتركب موجة متحركة.",
    "shake": "اهتزاز سريع بيهدى.", "glitch": "تقسيم ألوان وشرايح جلتش بنبضات عشوائية.", "flip": "بيتقلب زي الكارت.",
    "split": "النص الفوقاني والتحتاني بيدخلوا من ناحيتين.", "pulse": "نبض خفيف في الحجم.", "spin_in": "بيلف ويكبر لمكانه.",
    "karaoke": "تعبئة لون بتعدي على النص مع الكلام.",
}
