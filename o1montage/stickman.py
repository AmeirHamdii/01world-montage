"""Stickman animator: a jointed figure, motion presets, a text-command timeline, export (WebM with alpha, GIF, MP4, PNG)
and overlay on a video. Own code: forward kinematics + sine motion curves, drawn with OpenCV. No third-party assets.

Commands (English or Arabic), separated by commas or 'then':   walk 2, wave 1.5, jump, dance 3, run left 2
Each action takes an optional duration in seconds and an optional direction (left/right)."""
from __future__ import annotations
import math
import re
import subprocess
import numpy as np
import cv2
from .common import hex2rgb, run, ffmpeg

# ---------------------------------------------------------------- figure model (units: figure height = 1.0)
LEN = dict(torso=0.30, neck=0.035, head=0.075, upper=0.17, fore=0.16, thigh=0.22, shin=0.22)
STAND_POSE = dict(lean=0.0, sL=6, sR=-6, eL=8, eR=8, hL=0, hR=0, kL=0, kR=0, dy=0.0, tilt=0.0)

ACTIONS = {
    "idle": 2.0, "walk": 3.0, "run": 3.0, "jump": 1.2, "wave": 2.0, "dance": 3.0, "punch": 1.4, "kick": 1.4,
    "celebrate": 2.0, "sit": 2.0, "bow": 1.5, "think": 2.0, "clap": 2.0, "point": 1.6, "shrug": 1.4, "fall": 1.6,
}
ALIASES = {
    "يمشي": "walk", "امشي": "walk", "مشي": "walk", "يجري": "run", "اجري": "run", "جري": "run", "يقفز": "jump", "نط": "jump", "ينط": "jump", "قفز": "jump",
    "يلوح": "wave", "لوح": "wave", "سلام": "wave", "يرقص": "dance", "ارقص": "dance", "رقص": "dance", "يضرب": "punch", "ضرب": "punch", "لكمة": "punch",
    "يركل": "kick", "ركل": "kick", "شوط": "kick", "يحتفل": "celebrate", "احتفال": "celebrate", "يقعد": "sit", "اقعد": "sit", "قعد": "sit", "جلوس": "sit",
    "ينحني": "bow", "انحناء": "bow", "يفكر": "think", "تفكير": "think", "يصفق": "clap", "تصفيق": "clap", "يشاور": "point", "يشير": "point",
    "يهز": "shrug", "مش_عارف": "shrug", "يقع": "fall", "وقع": "fall", "ثابت": "idle", "وقوف": "idle", "stand": "idle", "hop": "jump", "dance": "dance",
    "wave": "wave", "hello": "wave", "applaud": "clap", "sitdown": "sit", "kneel": "bow", "stumble": "fall", "fight": "punch", "cheer": "celebrate",
}
DIRS = {"left": -1, "right": 1, "شمال": -1, "يسار": -1, "الشمال": -1, "يمين": 1, "اليمين": 1}
SPEED = {"walk": 0.32, "run": 0.85}
EXPR = {"happy": "happy", "sad": "sad", "angry": "angry", "surprised": "surprised", "neutral": "neutral"}
EXPR_AR = {"سعيد": "happy", "فرحان": "happy", "حزين": "sad", "زعلان": "sad", "غاضب": "angry", "متعصب": "angry", "متفاجئ": "surprised", "مندهش": "surprised"}


def parse_commands(text, default_dur=None):
    """'walk 2, wave 1.5, jump' -> [{action, dur, face}]. Raises ValueError with the list of valid actions on a typo."""
    segs = []
    quotes = []
    def _q(m):
        quotes.append(m.group(2))
        return f" Q{len(quotes) - 1}Q "
    text = re.sub(r"(say|says|يقول|قول)\s*[\"“«]([^\"”»]+)[\"”»]", _q, text or "")
    for part in re.split(r"[,\n؛;]|\bthen\b|\bثم\b|\band\b", text):
        toks = part.replace("،", " ").split()
        if not toks:
            continue
        act, dur, face, say, expr = None, None, None, None, None
        for tk in toks:
            k = tk.strip().lower()
            qm = re.fullmatch(r"q(\d+)q", k)
            if qm:
                say = quotes[int(qm.group(1))]
            elif k in EXPR or k in EXPR_AR:
                expr = EXPR.get(k) or EXPR_AR[k]
            elif k in ACTIONS:
                act = k
            elif k in ALIASES:
                act = ALIASES[k]
            elif k in DIRS:
                face = DIRS[k]
            else:
                m = re.fullmatch(r"(\d+(?:\.\d+)?)s?", k.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
                if m:
                    dur = float(m.group(1))
                else:
                    raise ValueError(f"unknown word '{tk}'. Actions: {', '.join(ACTIONS)}; directions: left, right")
        if act is None and (say or expr):
            act = "idle"
        if act is None:
            raise ValueError(f"no action in '{part.strip()}'. Actions: {', '.join(ACTIONS)}")
        segs.append({"action": act, "dur": float(dur or default_dur or ACTIONS[act]), "face": face, "say": say, "expr": expr})
    if not segs:
        raise ValueError("no commands given")
    return segs


def _s(x):
    return math.sin(x)


def motion(action, t, dur):
    """-> (pose delta dict, speed in figure heights per second) for local time t of `action`."""
    p = dict(STAND_POSE)
    sp = 0.0
    u = t / max(dur, 1e-6)
    if action == "idle":
        p.update(dy=0.004 * _s(t * 2.2), sL=6 + 2 * _s(t * 2.2), sR=-6 - 2 * _s(t * 2.2))
    elif action in ("walk", "run"):
        f = 2.0 if action == "walk" else 3.4
        ph = t * f * math.pi
        amp = 28 if action == "walk" else 50
        p.update(hL=amp * _s(ph), hR=-amp * _s(ph), kL=(40 if action == "walk" else 85) * max(0, math.cos(ph)), kR=(40 if action == "walk" else 85) * max(0, -math.cos(ph)),
                 sL=-amp * 1.1 * _s(ph), sR=amp * 1.1 * _s(ph), eL=20 if action == "walk" else 80, eR=20 if action == "walk" else 80,
                 lean=3 if action == "walk" else 14, dy=-0.012 * abs(_s(ph)) if action == "walk" else -0.03 * abs(_s(ph)))
        sp = SPEED[action]
    elif action == "jump":
        crouch = max(0, 1 - u * 5) if u < 0.2 else 0
        air = max(0, min(1, (u - 0.2) / 0.7))
        h = 0.32 * 4 * air * (1 - air)
        p.update(dy=-h + 0.07 * crouch, hL=-25 * crouch + 25 * (air > 0), hR=-25 * crouch + 5 * (air > 0), kL=70 * crouch + 60 * (air > 0), kR=70 * crouch + 40 * (air > 0),
                 sL=150 * (air > 0) - 20 * crouch, sR=150 * (air > 0) - 20 * crouch, eL=10, eR=10, lean=10 * crouch)
    elif action == "wave":
        p.update(sR=-155, eR=-25 * _s(t * 9) - 20 if False else 25 * _s(t * 9), sL=6, tilt=4 * _s(t * 3))
        p.update(sR=155, eR=30 * _s(t * 9))   # right arm up, forearm swings
    elif action == "dance":
        b = _s(t * 7)
        p.update(dy=-0.02 * abs(b), lean=7 * _s(t * 3.5), hL=15 * _s(t * 3.5), hR=-15 * _s(t * 3.5), kL=25 * max(0, b), kR=25 * max(0, -b),
                 sL=110 + 55 * _s(t * 3.5), sR=110 - 55 * _s(t * 3.5), eL=40 * _s(t * 7), eR=-40 * _s(t * 7), tilt=8 * _s(t * 3.5))
    elif action == "punch":
        k = max(0, _s(min(u * 1.0, 1) * math.pi))
        p.update(lean=14 * k, sR=70 * k - 10, eR=-60 * (1 - k) + 5, sL=-40 * k + 6, eL=110 * k, hL=20 * k, hR=-25 * k, kR=15 * k)
    elif action == "kick":
        k = max(0, _s(min(u, 1) * math.pi))
        p.update(lean=-10 * k, hL=80 * k, kL=-5 * k, hR=-8 * k, sL=-30 * k, sR=60 * k, dy=0)
    elif action == "celebrate":
        b = abs(_s(t * 6))
        p.update(dy=-0.07 * b, sL=165 + 10 * _s(t * 12), sR=165 - 10 * _s(t * 12), eL=5, eR=5, kL=30 * b, kR=30 * b, hL=10 * b, hR=-10 * b)
    elif action == "sit":
        k = min(1, u * 4)
        p.update(dy=0.22 * k, hL=88 * k, hR=88 * k, kL=88 * k, kR=88 * k, lean=-4 * k, sL=25 * k, sR=25 * k, eL=60 * k, eR=60 * k)
    elif action == "bow":
        k = _s(min(u, 1) * math.pi)
        p.update(lean=55 * k, sL=20 * k + 6, sR=-20 * k - 6, tilt=10 * k, hL=-10 * k, hR=-10 * k)
    elif action == "think":
        p.update(sR=130, eR=140, sL=-15, tilt=6 * _s(t * 1.2), eL=70, lean=2)
    elif action == "clap":
        c = abs(_s(t * 9))
        p.update(sL=55 + 10 * c, sR=-55 - 10 * c if False else 55 + 10 * c, eL=85 - 30 * c, eR=85 - 30 * c, dy=-0.004 * c)
    elif action == "point":
        k = min(1, u * 4)
        p.update(sR=85 * k - 6, eR=2, lean=6 * k, sL=6)
    elif action == "shrug":
        k = _s(min(u, 1) * math.pi)
        p.update(sL=40 * k + 6, sR=40 * k - 6 if False else 40 * k + 6, eL=-70 * k + 8, eR=-70 * k + 8, tilt=-9 * k, dy=0.008 * k)
    elif action == "fall":
        k = min(1, u * 1.6)
        p.update(lean=-85 * k, dy=0.36 * k, hL=40 * k, hR=20 * k, kL=60 * k, kR=30 * k, sL=140 * k, sR=120 * k)
    return p, sp


def skeleton(pose, x, ground, h, face=1):
    """Joint positions in pixels. x = hip x, ground = y of the feet line, h = figure height in px."""
    L = {k: v * h for k, v in LEN.items()}
    hip = np.array([x, ground - (L["thigh"] + L["shin"]) * 0.985 + pose["dy"] * h])

    def vec(a, ln):
        r = math.radians(a)
        return np.array([face * math.sin(r) * ln, math.cos(r) * ln])
    lean = math.radians(pose["lean"])
    up = np.array([face * math.sin(lean), -math.cos(lean)])
    neck = hip + up * L["torso"]
    tilt = math.radians(pose["tilt"] + pose["lean"] * 0.3)
    headc = neck + np.array([face * math.sin(tilt), -math.cos(tilt)]) * (L["neck"] + L["head"])
    sh = neck - up * 0.02 * h
    J = {"hip": hip, "neck": neck, "head": headc, "head_r": L["head"], "sh": sh}
    for side, sk, ek, hk, kk in (("L", "sL", "eL", "hL", "kL"), ("R", "sR", "eR", "hR", "kR")):
        el = sh + vec(pose[sk], L["upper"])
        J["el" + side] = el
        J["ha" + side] = el + vec(pose[sk] + pose[ek], L["fore"])
        kn = hip + vec(pose[hk], L["thigh"])
        J["kn" + side] = kn
        J["fo" + side] = kn + vec(pose[hk] - pose[kk], L["shin"])
    return J


STYLES = {
    "classic": dict(thick=9, head="ring", eyes=False),
    "bold": dict(thick=15, head="filled", eyes=False),
    "friendly": dict(thick=10, head="ring", eyes=True),
    "neon": dict(thick=8, head="ring", eyes=False, glow=True),
}


def draw_figure(canvas_rgba, J, color, thick, head="ring", eyes=False, glow=False, face=1, shadow=True, ground=None, expr=None, alpha=1.0):
    """Draw onto an RGBA uint8 canvas in place (anti-aliased, supersampled mask)."""
    H, W = canvas_rgba.shape[:2]
    ss = 2
    mask = np.zeros((H * ss, W * ss), np.uint8)
    P = lambda v: (int(v[0] * ss), int(v[1] * ss))
    th = max(int(thick * ss), 2)

    def seg(a, b):
        cv2.line(mask, P(a), P(b), 255, th, cv2.LINE_AA)
    for a, b in (("hip", "sh"), ("sh", "elL"), ("elL", "haL"), ("sh", "elR"), ("elR", "haR"), ("hip", "knL"), ("knL", "foL"), ("hip", "knR"), ("knR", "foR")):
        seg(J[a], J[b])
    seg(J["sh"], J["neck"])
    for k in ("elL", "elR", "knL", "knR", "hip", "sh"):
        cv2.circle(mask, P(J[k]), th // 2, 255, -1, cv2.LINE_AA)
    r = J["head_r"]
    hm = np.zeros_like(mask)
    cv2.circle(hm, P(J["head"]), int(r * ss), 255, -1 if head == "filled" else th, cv2.LINE_AA)
    mask = np.maximum(mask, hm)
    eye_pts = []
    if eyes or expr:
        for dx in (-0.35, 0.35):
            eye_pts.append((J["head"][0] + (dx + 0.25 * face) * r, J["head"][1] - 0.1 * r))
    m = cv2.resize(mask, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0 * alpha
    if shadow and ground is not None:
        sm = np.zeros((H, W), np.float32)
        cv2.ellipse(sm, (int(J["hip"][0]), int(ground)), (int(abs(J["head_r"]) * 4.2), max(int(J["head_r"] * 0.7), 2)), 0, 0, 360, 0.28, -1, cv2.LINE_AA)
        a = sm[..., None] * (1 - canvas_rgba[..., 3:4] / 255.0)
        canvas_rgba[..., :3] = (canvas_rgba[..., :3] * (1 - a) + 0 * a).astype(np.uint8)
        canvas_rgba[..., 3] = np.clip(canvas_rgba[..., 3] + (sm * 255 * (1 - canvas_rgba[..., 3] / 255.0)).astype(np.uint8), 0, 255)
    layers = []
    if glow:
        g = cv2.GaussianBlur(m, (0, 0), thick * 1.3)
        layers.append((np.clip(g * 1.6, 0, 1), tuple(int(c * 0.6 + 80) for c in color)))
    layers.append((m, color))
    for a, col in layers:
        al = a[..., None]
        base_a = canvas_rgba[..., 3:4].astype(np.float32) / 255.0
        out_a = al + base_a * (1 - al)
        rgb = (np.array(col, np.float32) * al + canvas_rgba[..., :3] * base_a * (1 - al)) / np.maximum(out_a, 1e-6)
        canvas_rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        canvas_rgba[..., 3] = np.clip(out_a[..., 0] * 255, 0, 255).astype(np.uint8)
    if eyes or expr:
        e = expr or "happy"
        for p in eye_pts:
            rr = max(int(r * (0.17 if e == "surprised" else 0.11)), 1)
            cv2.circle(canvas_rgba, (int(p[0]), int(p[1])), rr, (*color, int(255 * alpha)), -1 if e != "surprised" else max(rr // 3, 1), cv2.LINE_AA)
        cx = J["head"][0] + 0.25 * face * r
        my = J["head"][1] + 0.42 * r
        c4 = (*color, int(255 * alpha))
        w = max(int(r * 0.09), 1)
        if e == "happy":
            cv2.ellipse(canvas_rgba, (int(cx), int(my - 0.12 * r)), (int(r * 0.38), int(r * 0.26)), 0, 15, 165, c4, w, cv2.LINE_AA)
        elif e == "sad":
            cv2.ellipse(canvas_rgba, (int(cx), int(my + 0.18 * r)), (int(r * 0.3), int(r * 0.2)), 0, 195, 345, c4, w, cv2.LINE_AA)
        elif e == "surprised":
            cv2.circle(canvas_rgba, (int(cx), int(my)), max(int(r * 0.17), 1), c4, w, cv2.LINE_AA)
        elif e == "angry":
            cv2.line(canvas_rgba, (int(cx - 0.3 * r), int(my + 0.05 * r)), (int(cx + 0.3 * r), int(my + 0.05 * r)), c4, w, cv2.LINE_AA)
            for sgn in (-1, 1):
                ex = J["head"][0] + (sgn * 0.35 + 0.25 * face) * r
                ey = J["head"][1] - 0.1 * r
                cv2.line(canvas_rgba, (int(ex - sgn * 0.25 * r), int(ey - 0.32 * r)), (int(ex + sgn * 0.2 * r), int(ey - 0.12 * r)), c4, w, cv2.LINE_AA)
        else:
            cv2.line(canvas_rgba, (int(cx - 0.25 * r), int(my)), (int(cx + 0.25 * r), int(my)), c4, w, cv2.LINE_AA)
    return canvas_rgba


_BUBBLES = {}


def draw_bubble(canvas_rgba, text, J, W, H, h, op=1.0):
    """Speech bubble above the head (Arabic shaping handled by the text engine)."""
    from . import textfx as T
    from .common import load_brand
    key = (text, int(h))
    if key not in _BUBBLES:
        font = load_brand(None).get("font_body", "NotoKufiArabic-Bold.ttf")
        word = T.render_word(text, font, max(int(h * 0.095), 16), fill=(14, 58, 67), pad=2)
        bw, bh = word.shape[1] + int(h * 0.09), word.shape[0] + int(h * 0.06)
        box = T.rounded_rect(bw, bh, int(bh * 0.4), (255, 255, 255), 245)
        T.alpha_over_rgba(box, word, (bw - word.shape[1]) // 2, (bh - word.shape[0]) // 2)
        _BUBBLES[key] = box
    box = _BUBBLES[key]
    bh, bw = box.shape[:2]
    cx = min(max(J["head"][0], bw / 2 + 4), W - bw / 2 - 4)
    top = J["head"][1] - J["head_r"] * 1.8 - bh - 8
    x0, y0 = int(cx - bw / 2), int(max(top, 4))
    layer = np.zeros_like(canvas_rgba)
    layer[y0:y0 + bh, x0:x0 + bw] = box[: H - y0, : W - x0] if y0 + bh <= H else box[:H - y0]
    tail = np.array([[J["head"][0] - 8, y0 + bh - 1], [J["head"][0] + 8, y0 + bh - 1], [J["head"][0], J["head"][1] - J["head_r"] * 1.5]], np.int32)
    cv2.fillPoly(layer, [tail], (255, 255, 255, 245), cv2.LINE_AA)
    a = layer[..., 3:4].astype(np.float32) / 255.0 * op
    base_a = canvas_rgba[..., 3:4].astype(np.float32) / 255.0
    out_a = a + base_a * (1 - a)
    canvas_rgba[..., :3] = ((layer[..., :3] * a + canvas_rgba[..., :3] * base_a * (1 - a)) / np.maximum(out_a, 1e-6)).astype(np.uint8)
    canvas_rgba[..., 3] = (out_a[..., 0] * 255).astype(np.uint8)
    return canvas_rgba


class Timeline:
    def __init__(self, segments, start_x=0.5, face=1, blend=0.18):
        self.segs = segments
        self.start_x, self.face0, self.blend = start_x, face, blend
        self.total = sum(s["dur"] for s in segments)
        # integrate x position and facing, auto-turning at the screen edges
        self.keys = []
        x, face_, t0 = start_x, face, 0.0
        for s in segments:
            if s["face"]:
                face_ = s["face"]
            sp = SPEED.get(s["action"], 0.0)
            self.keys.append((t0, s["dur"], s["action"], x, face_, s.get("say"), s.get("expr")))
            if sp:
                x += face_ * sp * s["dur"] * 0.5   # figure heights -> screen fractions below
            t0 += s["dur"]
        self._xs = None
        self.cur = (None, None, 0, 1)

    def state(self, t, fig_frac_w):
        """(pose, x_fraction, face) at time t. fig_frac_w converts figure heights/s into screen widths."""
        t = min(max(t, 0), self.total - 1e-6)
        for i, (t0, d, act, x0, face, say, expr) in enumerate(self.keys):
            if t0 <= t < t0 + d:
                lt = t - t0
                pose, sp = motion(act, lt, d)
                dx = face * sp * lt * fig_frac_w
                x = x0 + dx
                if x > 0.9 or x < 0.1:     # turn at the edge: bounce position and face
                    x = min(max(x, 0.1), 0.9)
                if lt < self.blend and i > 0:    # blend from the previous action's last pose
                    pt0, pd, pact, px0, pf = self.keys[i - 1][:5]
                    prev, _ = motion(pact, pd, pd)
                    k = lt / self.blend
                    k = k * k * (3 - 2 * k)
                    pose = {key: prev[key] * (1 - k) + pose[key] * k for key in pose}
                self.cur = (say, expr, lt, d)
                return pose, x, face
        self.cur = (None, None, 0, 1)
        return dict(STAND_POSE), self.start_x, self.face0


def render_frames(commands, W=720, H=720, fps=30, color="#F7F2E7", style="classic", height_frac=0.62, ground_frac=0.9,
                  start_x=0.5, face=1, bg=None, thick=None, head=None, eyes=None, glow=None, shadow=True, default_dur=None, onion=0, expression=None):
    """Generator of RGBA frames (H, W, 4). bg=None keeps transparency, else a #RRGGBB background."""
    segs = parse_commands(commands, default_dur) if isinstance(commands, str) else commands
    st = {**STYLES.get(style, STYLES["classic"])}
    if style not in STYLES:
        raise ValueError(f"unknown stickman style '{style}'. choose: {', '.join(STYLES)}")
    tl = Timeline(segs, start_x, face)
    col = hex2rgb(color)
    h = H * height_frac
    th = (thick if thick is not None else st["thick"]) * W / 1080 * (1 if W >= 1080 else 1.0) * (H / 720 if H < 1080 else 1) ** 0.5
    ground = H * ground_frac
    n = int(round(tl.total * fps))
    bgc = hex2rgb(bg) if bg else None
    for i in range(n):
        t = i / fps
        pose, xf, fc = tl.state(t, h / W)
        say, ex, lt, dd = tl.cur
        ex = ex or expression
        J = skeleton(pose, xf * W, ground, h, fc)
        cv = np.zeros((H, W, 4), np.uint8)
        if bgc:
            cv[..., :3] = bgc; cv[..., 3] = 255
        for g in range(onion, 0, -1):     # onion skin: faint earlier poses
            pg, xg, fg = tl.state(max(t - g * 0.12, 0), h / W)
            draw_figure(cv, skeleton(pg, xg * W, ground, h, fg), col, th, head or st["head"], False, False, fg, False, None, None, 0.22 / g)
        tl.state(t, h / W)
        draw_figure(cv, J, col, th, head or st["head"], st["eyes"] if eyes is None else eyes, st.get("glow", False) if glow is None else glow, fc, shadow, ground, ex)
        if say:
            op = min(1.0, lt / 0.15, (dd - lt) / 0.2 + 0.0) if dd > 0.5 else 1.0
            draw_bubble(cv, say, J, W, H, h, max(op, 0.0))
        yield cv


def _encode(frames, out, W, H, fps):
    out = str(out)
    ext = out.rsplit(".", 1)[-1].lower()
    if ext == "png":
        import os
        os.makedirs(out + "_frames", exist_ok=True) if False else None
    if ext == "webm":
        args = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30", "-auto-alt-ref", "0"]
        pix = "rgba"
    elif ext == "gif":
        args = ["-vf", "split[a][b];[a]palettegen=reserve_transparent=1[p];[b][p]paletteuse=alpha_threshold=128", "-loop", "0"]
        pix = "rgba"
    elif ext == "mp4":
        args = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium"]
        pix = "rgb24"
    else:
        raise ValueError("output must end in .webm (transparent), .gif, or .mp4")
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", *args, out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f in frames:
            p.stdin.write((f if pix == "rgba" else f[..., :3]).tobytes())
        p.stdin.close()
    finally:
        rc = p.wait()
    if rc:
        raise RuntimeError("ffmpeg could not encode the stickman animation")
    return out


RATIOS = {"vertical": (1080, 1920, 0.36), "square": (1080, 1080, 0.62), "wide": (1920, 1080, 0.70)}


def ratio_size(ratio, scale=1.0):
    """'vertical' (9:16), 'square' (1:1) or 'wide' (16:9) -> (W, H, figure height fraction)."""
    if ratio not in RATIOS:
        raise ValueError(f"unknown ratio '{ratio}'. choose: {', '.join(RATIOS)}")
    W, H, hf = RATIOS[ratio]
    return int(W * scale) // 2 * 2, int(H * scale) // 2 * 2, hf


def export(commands, out, W=720, H=720, fps=30, **kw):
    """Render to .webm (transparent), .gif or .mp4 (give bg=#RRGGBB for mp4; defaults to a petrol background)."""
    if str(out).lower().endswith(".mp4") and not kw.get("bg"):
        kw["bg"] = "#0E3A43"
    segs = parse_commands(commands, kw.get("default_dur")) if isinstance(commands, str) else commands
    _encode(render_frames(segs, W, H, fps, **kw), out, W, H, fps)
    return {"output": str(out), "duration": round(sum(s["dur"] for s in segs), 2), "timeline": segs}


def overlay(video, out, commands, x=0.2, ground=0.92, size=0.34, fps=None, start=0.0, loop=True, **kw):
    """Composite the stickman over `video` (audio kept). size = figure height as a fraction of the video height.
    start = second at which the animation begins. loop repeats it to cover the whole video."""
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open video: {video}")
    W, H = int(cap.get(3)), int(cap.get(4))
    vfps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    segs = parse_commands(commands, kw.pop("default_dur", None)) if isinstance(commands, str) else commands
    gen_kw = dict(color=kw.get("color", "#F7F2E7"), style=kw.get("style", "classic"), height_frac=size, ground_frac=ground, start_x=x,
                  face=kw.get("face", 1), thick=kw.get("thick"), head=kw.get("head"), eyes=kw.get("eyes"), glow=kw.get("glow"), shadow=kw.get("shadow", True))
    anim_total = sum(s["dur"] for s in segs)
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{vfps}", "-i", "-", "-i", str(video),
           "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "veryfast", "-c:a", "copy", "-shortest", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tl = Timeline(segs, x, gen_kw["face"])
    th_default = STYLES.get(gen_kw["style"], STYLES["classic"])
    col = hex2rgb(gen_kw["color"])
    h = H * size
    n = 0
    try:
        while True:
            ok, f = cap.read()
            if not ok:
                break
            t = n / vfps - start
            n += 1
            rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
            if t >= 0 and (loop or t < anim_total):
                lt = t % anim_total if loop else t
                pose, xf, fc = tl.state(lt, h / W)
                say, ex, lt2, dd = tl.cur
                J = skeleton(pose, xf * W, H * ground, h, fc)
                cv = np.zeros((H, W, 4), np.uint8)
                thick = (gen_kw["thick"] if gen_kw["thick"] is not None else th_default["thick"]) * W / 1080 * 1.25
                draw_figure(cv, J, col, thick, gen_kw["head"] or th_default["head"], th_default["eyes"] if gen_kw["eyes"] is None else gen_kw["eyes"],
                            th_default.get("glow", False) if gen_kw["glow"] is None else gen_kw["glow"], fc, gen_kw["shadow"], H * ground, ex or kw.get("expression"))
                if say:
                    draw_bubble(cv, say, J, W, H, h, min(1.0, lt2 / 0.15) if dd > 0.5 else 1.0)
                a = cv[..., 3:4].astype(np.float32) / 255.0
                rgb = (rgb * (1 - a) + cv[..., :3] * a).astype(np.uint8)
            p.stdin.write(rgb.tobytes())
        p.stdin.close()
    finally:
        rc = p.wait()
        cap.release()
    if rc:
        raise RuntimeError("ffmpeg could not write the video")
    return {"output": str(out), "frames": n, "animation_seconds": round(anim_total, 2)}


def sheet(commands, out_png, W=360, H=360, cols=6, count=12, **kw):
    """Contact sheet of evenly spaced frames, for a quick visual check."""
    segs = parse_commands(commands) if isinstance(commands, str) else commands
    frames = list(render_frames(segs, W, H, 30, bg=kw.pop("bg", "#0E3A43"), **kw))
    idx = np.linspace(0, len(frames) - 1, count).astype(int)
    ims = [cv2.cvtColor(frames[i][..., :3], cv2.COLOR_RGB2BGR) for i in idx]
    rows = [np.hstack(ims[i:i + cols] + [np.zeros_like(ims[0])] * (cols - len(ims[i:i + cols]))) for i in range(0, len(ims), cols)]
    cv2.imwrite(str(out_png), np.vstack(rows))
    return str(out_png)
