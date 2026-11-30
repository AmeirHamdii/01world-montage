"""Studio: layered scene builder (2D layers placed in depth, moved by a virtual camera).

Own code, CPU only (numpy + OpenCV). Idea: flat cutouts in 3D space give a "big" look without a 3D engine.
Each layer has a depth z (0 = near, 1 = far). At rest the scene looks exactly as authored (a flat composite);
the camera move makes near layers move more than far ones (parallax). Everything is deterministic for a given seed.

Scene spec (dict, JSON or YAML file), every key optional except layers:
  size: vertical | square | wide | preview | "WxH"      fps: 30      duration: 6
  camera: dolly-in | dolly-out | lateral-track | push-through | orbit | crane | handheld | rack-focus | snap-assemble | pull-back-reveal | static
  camera_strength: 1.0   seed: 3   background: "#0E3A43" or an image path
  layers: [ {image, z: 0..1, x, y (fraction of frame, from centre), width (fraction of frame width), fit: cover|width, rot, opacity, cutout,
            enter: rise|drop|pop|slide-left|slide-right|zoom|fade, at, until, fixed, path: [{t, x, y, scale, rot, opacity}]}
            or a text layer {text, font, size, color, stroke, width, stagger, enter, at, x, y, z, fixed} ]
  snap: {at: seconds, dur: 0.55, flash: 0.35}            (layers fly in scattered, then snap into place)
  atmosphere: {fog, fog_color, light, light_color, grain, vignette}     (all 0..1, default 0)
  watermark: {image, pos: tl|tr|bl|br, opacity, scale}   bumper: {file, seconds, fade}
"""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
import cv2
from .common import Progress, log, hex2rgb

PRESETS = {"vertical": (1080, 1920), "square": (1080, 1080), "wide": (1920, 1080), "preview": (540, 960)}
CAMERAS = ["static", "dolly-in", "dolly-out", "lateral-track", "push-through", "orbit", "crane", "handheld", "rack-focus", "snap-assemble", "pull-back-reveal"]
F = 800.0          # focal length in depth units
ZSPAN = 600.0      # depth units for z=1
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def parse_size(size):
    if isinstance(size, (tuple, list)):
        return int(size[0]), int(size[1])
    s = str(size or "vertical").lower()
    if s in PRESETS:
        return PRESETS[s]
    try:
        w, h = s.split("x")
        return int(w), int(h)
    except ValueError:
        raise ValueError(f"unknown size '{size}': use {', '.join(PRESETS)} or WxH")


def _ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _back(t, k=1.7):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + (k + 1) * t ** 3 + k * t ** 2


def camera_at(name, u, W, H, s=1.0, seed=3):
    """Camera state at progress u in 0..1: x, y (pixels), z (depth units, + = forward), roll (degrees), focus (depth units or None)."""
    c = dict(x=0.0, y=0.0, z=0.0, roll=0.0, focus=None)
    e = _ease(u)
    if name == "dolly-in":
        c["z"] = 320 * s * e
    elif name == "dolly-out":
        c["z"] = -320 * s * e
    elif name == "lateral-track":
        c["x"] = (e - 0.5) * 0.2 * W * s
        c["z"] = 40 * s
    elif name == "push-through":
        c["z"] = 780 * s * u ** 1.6
    elif name == "orbit":
        th = (u - 0.5) * 1.2 * s
        c["x"] = 0.26 * W * math.sin(th)
        c["z"] = 900 * (1 - math.cos(th))
        c["roll"] = -2.5 * math.sin(th * 2)
    elif name == "crane":
        c["y"] = (0.5 - e) * 0.2 * H * s
        c["z"] = 120 * s * e
    elif name == "handheld":
        r = np.random.RandomState(seed); ph = r.rand(6) * 6.28
        t = u * 9
        c["x"] = W * 0.006 * s * (math.sin(t * 1.3 + ph[0]) + 0.5 * math.sin(t * 2.9 + ph[1]))
        c["y"] = H * 0.005 * s * (math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 3.3 + ph[3]))
        c["roll"] = 0.35 * s * math.sin(t * 1.1 + ph[4])
        c["z"] = 60 * s * e
    elif name == "rack-focus":
        c["z"] = 90 * s * e
        c["focus"] = (1.0 - e) * ZSPAN * 1.05 - 0.02 * ZSPAN
    elif name == "snap-assemble":
        c["z"] = 140 * s * e
    elif name == "pull-back-reveal":
        c["z"] = 680 * s * (1 - _ease(min(u * 1.25, 1.0)))
    elif name != "static":
        raise ValueError(f"unknown camera '{name}': {', '.join(CAMERAS)}")
    return c


def _rgb(v, default):
    if v is None:
        return np.array(default, np.float32)
    return np.array(hex2rgb(v) if isinstance(v, str) else v, np.float32)


def _load_rgba(path):
    im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(f"cannot read image: {path}")
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    elif im.shape[2] == 3:
        im = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA)
    return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)


def _cutout(rgba):
    """Optional: cut the person out of a photo (MediaPipe matte, same as the captions 'behind' style)."""
    from . import matte
    pm = matte.try_matte()
    if pm is None:
        log("cutout unavailable (no person matte); layer kept as is")
        return rgba
    m = pm.mask(np.ascontiguousarray(rgba[..., :3]), 0.0)
    out = rgba.copy()
    out[..., 3] = (out[..., 3].astype(np.float32) * m).astype(np.uint8)
    return out


ENTER_PRESETS = ["fade", "rise", "drop", "pop", "slide-left", "slide-right", "zoom"]
KEY_FIELDS = ("x", "y", "scale", "rot", "opacity")


def _parse_keys(path, W, H):
    """Layer motion path: [{t, x, y, scale, rot, opacity}, ...]. x and y are frame fractions from the centre. Fields you leave out stay as they are."""
    if not path:
        return None
    out = {}
    for k in sorted(path, key=lambda k: float(k["t"])):
        for f in KEY_FIELDS:
            if f in k:
                v = float(k[f]) * (W if f == "x" else H if f == "y" else 1.0)
                out.setdefault(f, []).append((float(k["t"]), v))
    return out


def _key_value(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * _ease((t - t0) / max(t1 - t0, 1e-6))
    return pts[-1][1]


def _enter(preset, q, W, H):
    """Enter animation at progress q (0..1): returns dx, dy, scale factor, opacity factor."""
    e = _ease(q)
    if preset == "rise":
        return 0, 0.06 * H * (1 - e), 1.0, e
    if preset == "drop":
        return 0, -0.08 * H * (1 - e), 1.0, e
    if preset == "pop":
        return 0, 0, 0.6 + 0.4 * _back(q), min(q * 3, 1.0)
    if preset == "slide-left":
        return -0.15 * W * (1 - e), 0, 1.0, e
    if preset == "slide-right":
        return 0.15 * W * (1 - e), 0, 1.0, e
    if preset == "zoom":
        return 0, 0, 1.6 - 0.6 * e, e
    return 0, 0, 1.0, e


def text_layer_specs(spec, W, H):
    """A text layer becomes one small layer per word, each with its own staggered enter animation.
    Text comes from the scene file (a reviewed text, never raw speech-to-text). Missing glyphs are refused."""
    from . import textfx as T, qa as Q
    txt = str(spec["text"]).strip()
    font = spec.get("font", "NotoKufiArabic-Black.ttf")
    bad = Q.check_glyphs(txt, font)
    if bad:
        raise ValueError("these characters are missing from the font, fix the text first: " + "".join(sorted(set(bad))))
    size = int(float(spec.get("size", 0.085)) * W)
    color = _rgb(spec.get("color"), (255, 255, 255)).astype(int).tolist()
    stroke = int(spec.get("stroke", 0))
    maxw = float(spec.get("width", 0.82)) * W
    rtl = T.is_rtl(txt)
    words = [T.render_word(w, font, size, fill=tuple(color), stroke=stroke) for w in txt.split()]
    gap = int(size * 0.28)
    lines, cur, cw = [], [], 0
    for i, im in enumerate(words):
        if cur and cw + gap + im.shape[1] > maxw:
            lines.append(cur); cur, cw = [], 0
        cur.append(i); cw += im.shape[1] + (gap if len(cur) > 1 else 0)
    if cur:
        lines.append(cur)
    lh = int(size * 1.45)
    total_h = lh * len(lines)
    ax = float(spec.get("x", 0.0)); ay = float(spec.get("y", 0.0))
    out = []
    en = spec.get("enter", "rise")
    en = {"preset": en} if isinstance(en, str) else dict(en or {})
    at = float(en.get("at", spec.get("at", 0.3))); stag = float(spec.get("stagger", 0.09))
    for li, line in enumerate(lines):
        widths = [words[i].shape[1] for i in line]
        lw = sum(widths) + gap * (len(line) - 1)
        order = list(reversed(line)) if rtl else list(line)          # Arabic reads right to left: the first word is the rightmost
        x = -lw / 2
        for i in order:
            im = words[i]
            cxw = x + im.shape[1] / 2
            x += im.shape[1] + gap
            cyw = -total_h / 2 + lh * li + lh / 2
            k = line.index(i)
            out.append({**{kk: v for kk, v in spec.items() if kk in ("z", "opacity", "rot", "until", "fixed")},
                        "_rgba": im, "_native": True, "x": ax + cxw / W, "y": ay + cyw / H, "z": spec.get("z", 0.1),
                        "enter": {"preset": en.get("preset", "rise"), "at": at + stag * (sum(len(l) for l in lines[:li]) + k), "dur": float(en.get("dur", 0.5))}})
    return out


class Layer:
    def __init__(self, spec, W, H, idx, n):
        spec = {"image": spec} if isinstance(spec, (str, Path)) else dict(spec)
        self.z = float(spec.get("z", 1.0 - idx / max(n - 1, 1)))
        self.zw = self.z * ZSPAN
        self.x, self.y = float(spec.get("x", 0.0)) * W, float(spec.get("y", 0.0)) * H
        self.rot = float(spec.get("rot", 0.0))
        self.opacity = float(spec.get("opacity", 1.0))
        self.scale = float(spec.get("scale", 1.0))
        rgba = spec["_rgba"] if "_rgba" in spec else _load_rgba(spec["image"])
        if spec.get("cutout"):
            rgba = _cutout(rgba)
        h, w = rgba.shape[:2]
        fit = spec.get("fit", "width")
        if spec.get("_native"):
            k = 1.0
        elif fit == "cover":
            # big enough to cover the frame even at the farthest depth under camera motion (margin for parallax)
            k = max(W / w, H / h) * 1.18
        else:
            k = float(spec.get("width", 0.7)) * W / w
        rgba = cv2.resize(rgba, (max(int(w * k), 2), max(int(h * k), 2)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        a = rgba[..., 3:4].astype(np.float32) / 255.0
        self.pm = np.concatenate([rgba[..., :3].astype(np.float32) * a, a * 255.0], axis=2).astype(np.uint8)   # premultiplied RGBA
        self.h, self.w = self.pm.shape[:2]
        self.cache = {}
        # timing: enter preset, show-from time, fade-out time; keyframes (x, y, scale, rot, opacity over time)
        en = spec.get("enter")
        if isinstance(en, str):
            en = {"preset": en}
        self.enter = None
        if en or spec.get("at") is not None:
            en = en or {}
            pr = en.get("preset", "fade")
            if pr not in ENTER_PRESETS:
                raise ValueError(f"unknown enter preset '{pr}': {', '.join(ENTER_PRESETS)}")
            self.enter = dict(preset=pr, at=float(en.get("at", spec.get("at", 0.0))), dur=float(en.get("dur", 0.5)))
        self.fixed = bool(spec.get("fixed", False))        # fixed: ignores the camera (a title that stays put while the scene moves)
        self.until = float(spec["until"]) if spec.get("until") is not None else None
        self.keys = _parse_keys(spec.get("path"), W, H)
        # scatter pose for the snap-assemble intro (own seeded random per layer)
        r = np.random.RandomState(int(spec.get("seed", 11 + idx * 7)))
        self.s_dx, self.s_dy = (r.rand() - 0.5) * 0.9 * W, (r.rand() - 0.5) * 0.8 * H
        self.s_rot = (r.rand() - 0.5) * 50
        self.s_scale = 0.55 + r.rand() * 1.0
        self.v = ((r.rand(2) - 0.5) * 0.06 * W)

    def sprite(self, blur):
        b = int(round(blur * 2)) / 2.0
        if b < 0.6:
            return self.pm
        key = round(b)
        if key not in self.cache:
            k = int(key) * 2 + 1
            self.cache[key] = cv2.GaussianBlur(self.pm, (k, k), 0)
            if len(self.cache) > 12:
                self.cache.pop(next(iter(self.cache)))
        return self.cache[key]


class Scene:
    def __init__(self, spec: dict):
        self.spec = spec
        self.W, self.H = parse_size(spec.get("size"))
        self.fps = int(spec.get("fps", 30))
        self.duration = float(spec.get("duration", 6))
        self.camera = spec.get("camera", "dolly-in")
        self.strength = float(spec.get("camera_strength", 1.0))
        self.seed = int(spec.get("seed", 3))
        raw = spec.get("layers") or []
        if not raw:
            raise ValueError("the scene needs at least one layer")
        flat = []
        for sp_ in raw:
            if isinstance(sp_, dict) and "text" in sp_ and "image" not in sp_:
                flat.extend(text_layer_specs(sp_, self.W, self.H))
            else:
                flat.append(sp_)
        self.layers = [Layer(s, self.W, self.H, i, len(flat)) for i, s in enumerate(flat)]
        self.layers.sort(key=lambda l: -l.zw)           # far first
        bg = spec.get("background", "#0E3A43")
        self.bg_img = None
        if isinstance(bg, str) and Path(bg).suffix.lower() in IMG_EXT:
            im = cv2.cvtColor(cv2.imread(bg), cv2.COLOR_BGR2RGB)
            k = max(self.W / im.shape[1], self.H / im.shape[0])
            im = cv2.resize(im, (int(im.shape[1] * k) + 1, int(im.shape[0] * k) + 1))
            y0, x0 = (im.shape[0] - self.H) // 2, (im.shape[1] - self.W) // 2
            self.bg_img = np.ascontiguousarray(im[y0:y0 + self.H, x0:x0 + self.W]).astype(np.float32)
            self.bg = self.bg_img.mean((0, 1))
        else:
            self.bg = _rgb(bg, hex2rgb("#0E3A43"))
        at = spec.get("atmosphere") or {}
        self.fog = float(at.get("fog", 0)); self.fog_col = _rgb(at.get("fog_color"), self.bg)
        self.light = float(at.get("light", 0)); self.light_col = _rgb(at.get("light_color"), hex2rgb("#FFD9A8"))
        self.grain = float(at.get("grain", 0)); self.vig = float(at.get("vignette", 0))
        sn = spec.get("snap")
        if sn is None and self.camera == "snap-assemble":
            sn = {}
        self.snap = None
        if sn is not None:
            at_ = float(sn.get("at", self.duration * 0.38))
            self.snap = dict(at=at_, dur=float(sn.get("dur", 0.55)), flash=float(sn.get("flash", 0.35)))
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        d = np.sqrt(((xx - self.W / 2) / (self.W / 2)) ** 2 + ((yy - self.H / 2) / (self.H / 2)) ** 2)
        self.vmask = (1 - self.vig * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
        lx, ly = self.W * 0.2, self.H * 0.15
        self.lmask = np.exp(-(((xx - lx) / (self.W * 0.7)) ** 2 + ((yy - ly) / (self.H * 0.55)) ** 2))[..., None].astype(np.float32)
        self.wm = self._watermark(spec.get("watermark"))
        self.bumper = self._bumper(spec.get("bumper"))
        self.total = self.duration + (self.bumper["seconds"] if self.bumper else 0.0)

    # ---------- extras
    def _watermark(self, w):
        if not w:
            return None
        rgba = _load_rgba(w["image"])
        k = float(w.get("scale", 0.14)) * self.W / rgba.shape[1]
        rgba = cv2.resize(rgba, (max(int(rgba.shape[1] * k), 2), max(int(rgba.shape[0] * k), 2)), interpolation=cv2.INTER_AREA)
        a = rgba[..., 3:4].astype(np.float32) / 255.0 * float(w.get("opacity", 0.85))
        m = int(0.04 * self.W)
        h, wd = rgba.shape[:2]
        pos = w.get("pos", "br")
        x0 = m if pos[1] == "l" else self.W - wd - m
        y0 = m if pos[0] == "t" else self.H - h - m
        return dict(rgb=rgba[..., :3].astype(np.float32), a=a, x0=x0, y0=y0)

    def _bumper(self, b):
        if not b:
            return None
        p = Path(b["file"])
        if not p.exists():
            raise FileNotFoundError(f"bumper not found: {p}")
        d = dict(seconds=float(b.get("seconds", 1.5)), fade=float(b.get("fade", 0.25)), path=p, cap=None, img=None)
        if p.suffix.lower() in IMG_EXT:
            im = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
            k = max(self.W / im.shape[1], self.H / im.shape[0])
            im = cv2.resize(im, (int(im.shape[1] * k) + 1, int(im.shape[0] * k) + 1))
            y0, x0 = (im.shape[0] - self.H) // 2, (im.shape[1] - self.W) // 2
            d["img"] = np.ascontiguousarray(im[y0:y0 + self.H, x0:x0 + self.W])
        else:
            d["cap"] = cv2.VideoCapture(str(p))
            if not d["cap"].isOpened():
                raise FileNotFoundError(f"cannot open bumper video: {p}")
        return d

    def _bumper_frame(self, t):
        b = self.bumper
        if b["img"] is not None:
            return b["img"].astype(np.float32)
        ok, fr = b["cap"].read()
        if not ok:
            b["cap"].set(cv2.CAP_PROP_POS_FRAMES, 0); ok, fr = b["cap"].read()
        fr = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        k = max(self.W / fr.shape[1], self.H / fr.shape[0])
        fr = cv2.resize(fr, (int(fr.shape[1] * k) + 1, int(fr.shape[0] * k) + 1))
        y0, x0 = (fr.shape[0] - self.H) // 2, (fr.shape[1] - self.W) // 2
        return fr[y0:y0 + self.H, x0:x0 + self.W].astype(np.float32)

    # ---------- render
    def main_frame(self, t):
        W, H = self.W, self.H
        u = t / self.duration if self.duration > 0 else 0.0
        cam = camera_at(self.camera, u, W, H, self.strength, self.seed)
        canvas = (self.bg_img.copy() if self.bg_img is not None else np.empty((H, W, 3), np.float32))
        if self.bg_img is None:
            canvas[:] = self.bg
        cx, cy = W / 2, H / 2
        cr, sr = math.cos(math.radians(cam["roll"])), math.sin(math.radians(cam["roll"]))
        flash = 0.0
        for i, L in enumerate(self.layers):
            den = F + L.zw - cam["z"]
            if L.fixed:
                fade, sd, k = 1.0, 1.0, 1.0
                px, py, rot, sc, op = cx + L.x, cy + L.y, L.rot, L.scale, L.opacity
            else:
                if den < 120:
                    continue                                # passed behind the camera
                fade = min(max((den - 120) / 160, 0.0), 1.0)    # fade out when the camera pushes through it
                sd = F / den
                k = sd * (F + L.zw) / F                     # at rest k == 1: the scene looks as authored
                px, py, rot, sc, op = cx + L.x * k - cam["x"] * sd, cy + L.y * k - cam["y"] * sd, L.rot, L.scale, L.opacity * fade
            if L.keys:
                kv = {f: _key_value(p_, t) for f, p_ in L.keys.items()}
                px += (kv["x"] - L.x) * k if "x" in kv else 0.0
                py += (kv["y"] - L.y) * k if "y" in kv else 0.0
                sc *= kv.get("scale", L.scale) / L.scale if "scale" in kv else 1.0
                rot = kv.get("rot", rot)
                op *= kv.get("opacity", L.opacity) / L.opacity if "opacity" in kv and L.opacity else 1.0
            if L.enter:
                q = (t - L.enter["at"]) / L.enter["dur"]
                if q <= 0:
                    continue
                if q < 1:
                    edx, edy, esc, eop = _enter(L.enter["preset"], q, W, H)
                    px += edx * k; py += edy * k; sc *= esc; op *= eop
            if L.until is not None:
                if t >= L.until:
                    continue
                if t > L.until - 0.25:
                    op *= (L.until - t) / 0.25
            if self.snap:
                s0 = self.snap["at"] + i * 0.05
                q = (t - s0) / self.snap["dur"]
                if q < 1:
                    fly = 1 - _back(q) if q > 0 else 1.0
                    drift = (t - s0) if q <= 0 else 0.0
                    px += (L.s_dx + L.v[0] * drift) * fly * k; py += (L.s_dy + L.v[1] * drift) * fly * k
                    rot += L.s_rot * fly; sc *= 1 + (L.s_scale - 1) * fly
                    op *= 0.55 + 0.45 * min(max(q + 1, 0), 1) if q <= 0 else 1.0
                if abs(t - s0 - self.snap["dur"]) < 0.12:
                    flash = max(flash, self.snap["flash"] * (1 - abs(t - s0 - self.snap["dur"]) / 0.12) * (1 if t >= s0 + self.snap["dur"] else 0.4))
            blur = 0.0
            if cam["focus"] is not None:
                blur = abs(L.zw - cam["focus"]) / ZSPAN * 9 * k
            spr = L.sprite(blur)
            kk = k * sc
            a_, b_ = math.radians(rot), None
            # sprite centre -> (px, py), scale kk, rotation rot; then roll about the frame centre
            ca, sa = math.cos(a_) * kk, math.sin(a_) * kk
            M = np.array([[ca, -sa, px - ca * L.w / 2 + sa * L.h / 2], [sa, ca, py - sa * L.w / 2 - ca * L.h / 2], [0, 0, 1]], np.float64)
            Rr = np.array([[cr, -sr, cx - cr * cx + sr * cy], [sr, cr, cy - sr * cx - cr * cy], [0, 0, 1]], np.float64)
            M = (Rr @ M)[:2]
            w = cv2.warpAffine(spr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            a = w[..., 3:4].astype(np.float32) / 255.0 * op
            rgb = w[..., :3].astype(np.float32) * (op / 1.0)
            if self.fog > 0:
                f = min(self.fog * (0.25 + 0.75 * L.z), 0.95)
                rgb = rgb * (1 - f) + self.fog_col * a * f
            canvas = canvas * (1 - a) + rgb
        if self.light > 0:
            pulse = 0.85 + 0.15 * math.sin(t * 1.7)
            canvas = canvas + self.lmask * self.light_col * (self.light * 0.55 * pulse)
        if flash > 0:
            canvas = canvas + (255 - canvas) * flash
        if self.vig > 0:
            canvas = canvas * self.vmask
        if self.grain > 0:
            rs = np.random.RandomState(int(t * self.fps) + 1000 * self.seed)
            canvas = canvas + rs.randn(H, W, 1).astype(np.float32) * (self.grain * 40)
        return canvas

    def frame(self, t):
        if t >= self.duration and self.bumper:
            fr = self._bumper_frame(t - self.duration)
            tt = t - self.duration
            f = self.bumper["fade"]
            if f > 0 and tt < f:                             # cross-fade from the last scene frame
                fr = fr * _ease(tt / f) + self.main_frame(self.duration - 1e-3) * (1 - _ease(tt / f))
        else:
            fr = self.main_frame(min(t, self.duration))
        if self.wm:
            w = self.wm; h, wd = w["a"].shape[:2]
            roi = fr[w["y0"]:w["y0"] + h, w["x0"]:w["x0"] + wd]
            fr[w["y0"]:w["y0"] + h, w["x0"]:w["x0"] + wd] = roi * (1 - w["a"]) + w["rgb"] * w["a"]
        return np.clip(fr, 0, 255).astype(np.uint8)


def load_spec(path):
    p = Path(path)
    txt = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        import json
        spec = json.loads(txt)
    else:
        import yaml
        spec = yaml.safe_load(txt)
    base = p.parent
    def fix(v):
        return str(base / v) if isinstance(v, str) and not Path(v).is_absolute() and (base / v).exists() else v
    for L in spec.get("layers", []):
        if isinstance(L, dict) and "image" in L:
            L["image"] = fix(L["image"])
    spec["layers"] = [fix(L) if isinstance(L, str) else L for L in spec.get("layers", [])]
    if isinstance(spec.get("background"), str):
        spec["background"] = fix(spec["background"])
    for k, f in (("watermark", "image"), ("bumper", "file")):
        if spec.get(k):
            spec[k][f] = fix(spec[k][f])
    return spec


def auto_spec(images, camera="dolly-in", size="vertical", duration=6.0, **kw):
    """Quick scene from a list of images: the first is the background (far, covers the frame), the rest are spread from far to near."""
    images = [str(i) for i in images]
    layers = [{"image": images[0], "fit": "cover", "z": 1.0}]
    rest = images[1:]
    for i, im in enumerate(rest):
        z = 0.75 * (1 - i / max(len(rest) - 1, 1)) if len(rest) > 1 else 0.3
        layers.append({"image": im, "z": round(z, 3), "width": 0.72 - 0.04 * i, "y": round(-0.04 + 0.06 * (i % 3 - 1), 3), "x": round(0.05 * (i % 2 * 2 - 1), 3)})
    spec = dict(layers=layers, camera=camera, size=size, duration=duration)
    spec.update({k: v for k, v in kw.items() if v is not None})
    return spec


def studio(spec, out, still=None, progress=None):
    """Render a scene spec (dict or file path) to an MP4. `still`: also write a PNG of that second. Returns a summary dict."""
    from .engine import encode_frames
    if isinstance(spec, (str, Path)):
        spec = load_spec(spec)
    sc = Scene(spec)
    prog = progress or Progress()
    if still is not None:
        import PIL.Image as PI
        Path(str(out)).parent.mkdir(parents=True, exist_ok=True)
        png = str(out) + ".png" if not str(out).lower().endswith(".png") else str(out)
        PI.fromarray(sc.frame(float(still))).save(png)
        return {"still": png}
    encode_frames(sc.frame, sc.total, sc.W, sc.H, sc.fps, out, prog)
    log(f"studio: {sc.camera}, {len(sc.layers)} layers, {sc.W}x{sc.H}, {sc.total:.1f}s")
    return {"out": str(out), "size": [sc.W, sc.H], "fps": sc.fps, "duration": round(sc.total, 2), "camera": sc.camera, "layers": len(sc.layers),
            "snap": sc.snap, "bumper": bool(sc.bumper), "watermark": bool(sc.wm)}


def demo_layers(folder, size=(1080, 1920)):
    """Write a synthetic demo set (own drawings, no third-party material) and return a ready spec. Used by `studio --demo` and the tests."""
    from PIL import Image, ImageDraw
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    W, H = size
    bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(14 + 20 * t), int(58 + 30 * t), int(67 + 30 * t)))
    for i in range(14):
        d.ellipse([(i * 137) % W - 40, (i * 251) % H - 40, (i * 137) % W + 40, (i * 251) % H + 40], outline=(255, 255, 255), width=2)
    bg.save(folder / "bg.jpg")

    def card(name, w, h, col, kind):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
        if kind == "round":
            dd.rounded_rectangle([0, 0, w - 1, h - 1], radius=w // 12, fill=col)
            dd.rounded_rectangle([w // 10, h // 12, w - w // 10, h // 3], radius=w // 40, fill=(255, 255, 255, 230))
            for j in range(3):
                dd.rounded_rectangle([w // 10, h // 2 + j * h // 8, w - w // 10 - j * w // 7, h // 2 + j * h // 8 + h // 18], radius=h // 40, fill=(255, 255, 255, 160))
        elif kind == "circle":
            dd.ellipse([0, 0, w - 1, h - 1], fill=col); dd.ellipse([w // 4, h // 4, w - w // 4, h - h // 4], outline=(255, 255, 255, 255), width=w // 20)
        else:
            dd.polygon([(w // 2, 0), (w, h // 2), (w // 2, h), (0, h // 2)], fill=col)
        im.save(folder / name)
    card("phone.png", 420, 760, (247, 242, 231, 255), "round")
    card("sticker.png", 300, 300, (255, 138, 112, 255), "circle")
    card("card.png", 560, 340, (143, 214, 196, 255), "round")
    card("gem.png", 260, 260, (255, 138, 112, 255), "diamond")
    return {"layers": [
        {"image": str(folder / "bg.jpg"), "fit": "cover", "z": 1.0},
        {"image": str(folder / "card.png"), "z": 0.7, "x": -0.12, "y": -0.22, "width": 0.52},
        {"image": str(folder / "gem.png"), "z": 0.55, "x": 0.3, "y": 0.12, "width": 0.2},
        {"image": str(folder / "phone.png"), "z": 0.3, "x": 0.0, "y": 0.04, "width": 0.4},
        {"image": str(folder / "sticker.png"), "z": 0.0, "x": -0.28, "y": 0.28, "width": 0.24},
    ], "atmosphere": {"fog": 0.35, "light": 0.3, "grain": 0.03, "vignette": 0.35}}
