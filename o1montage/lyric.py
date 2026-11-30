"""Lyric-edit preset ("candy" style): a beat-grid driven lyric video from a reviewed lyric file, photos and a song.

Own code. Ideas from a public style study (beat grid, one hero text style per scene, rotating photo treatments, light-streak
continuity, one breather beat, signature outro). Lyrics come from a reviewed text file, never from speech-to-text (Arabic rule).
Everything is deterministic for a given seed."""
from __future__ import annotations
import colorsys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter
from . import audio as A
from . import textfx as T
from . import qa as Q
from .common import Progress, log

FONT_MAIN = "NotoKufiArabic-Black.ttf"      # max two fonts per edit: one display, one clean
FONT_CALLI = "ArefRuqaa-Bold.ttf"
HERO_STYLES = ["plaque", "sticker", "glow"]
TREATMENTS = ["card", "circle", "diamond", "stamp"]
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def read_lyrics(path):
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l and not l.startswith("#")]
    if not lines:
        raise ValueError("the lyric file has no lines")
    return lines


def list_photos(spec):
    out = []
    for s in ([spec] if isinstance(spec, (str, Path)) else list(spec)):
        p = Path(s)
        out += sorted(q for q in p.iterdir() if q.suffix.lower() in IMG_EXT) if p.is_dir() else [p]
    if not out:
        raise ValueError("no photos given")
    return out


def palette_from(img_rgb):
    """bg colour = most saturated cluster of the photo, light = lightest cluster, dark = a deep version of bg."""
    small = cv2.resize(img_rgb, (48, 48)).reshape(-1, 3).astype(np.float32)
    _, lab, cen = cv2.kmeans(small, 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    def sat(c): return colorsys.rgb_to_hsv(*(c / 255))[1] * (0.4 + colorsys.rgb_to_hsv(*(c / 255))[2])
    bg = max(cen, key=sat)
    h, s, v = colorsys.rgb_to_hsv(*(bg / 255))
    bg = np.array(colorsys.hsv_to_rgb(h, min(1, max(s, 0.55) * 1.1), min(0.95, max(v, 0.55)))) * 255
    dark = np.array(colorsys.hsv_to_rgb(h, min(1, s + 0.1), 0.22)) * 255
    return tuple(int(x) for x in bg), (250, 247, 240), tuple(int(x) for x in dark)


def _halftone(W, H, color, alpha=0.10, step=18):
    img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
    for y in range(0, H + step, step):
        for x in range(0, W + step, step):
            r = step * 0.28 * (0.4 + 0.6 * (x + y) / (W + H))
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return (np.array(img, np.float32) / 255 * alpha)[..., None]


def make_bg(W, H, bg, kind):
    base = np.zeros((H, W, 3), np.float32); base[:] = bg
    if kind == 0:
        ht = _halftone(W, H, bg); base = base * (1 - ht) + 255 * ht
    elif kind == 1:   # diagonal stripes
        yy, xx = np.mgrid[0:H, 0:W]; m = (((xx + yy) // 40) % 2)[..., None] * 0.10
        base = base * (1 - m) + 255 * m
    else:             # radial focus lines
        yy, xx = np.mgrid[0:H, 0:W]; ang = np.arctan2(yy - H / 2, xx - W / 2); m = ((np.floor(ang * 24 / np.pi) % 2) == 0)[..., None] * 0.12
        base = base * (1 - m) + 0 * m
    return base.astype(np.uint8)


def treat(photo_rgb, kind, size, accent):
    """RGBA photo treatment, roughly size x size."""
    s = int(size)
    h, w = photo_rgb.shape[:2]; c = min(h, w)
    crop = photo_rgb[(h - c) // 2:(h - c) // 2 + c, (w - c) // 2:(w - c) // 2 + c]
    crop = cv2.resize(crop, (s, s), interpolation=cv2.INTER_AREA)
    pad = max(6, s // 18)
    if kind == "card":      # white polaroid border + shadow
        W2, H2 = s + 2 * pad, s + pad + pad * 3
        out = np.zeros((H2 + 20, W2 + 20, 4), np.uint8)
        card = Image.new("RGBA", (W2, H2), (255, 255, 255, 255)); card.paste(Image.fromarray(crop), (pad, pad))
        sh = Image.new("RGBA", out.shape[1::-1], (0, 0, 0, 0)); sh.paste((0, 0, 0, 110), (16, 16, 16 + W2, 16 + H2))
        sh = sh.filter(ImageFilter.GaussianBlur(6)); sh.alpha_composite(card, (4, 4))
        return np.array(sh)
    mask = Image.new("L", (s * 2, s * 2), 0); d = ImageDraw.Draw(mask)
    if kind == "circle":
        d.ellipse((4, 4, s * 2 - 5, s * 2 - 5), fill=255)
    elif kind == "diamond":
        d.polygon([(s, 4), (s * 2 - 5, s), (s, s * 2 - 5), (4, s)], fill=255)
    else:                   # stamp: scalloped perforated edge
        d.rectangle((s // 8, s // 8, s * 2 - s // 8, s * 2 - s // 8), fill=255)
        for i in range(0, s * 2, s // 5):
            for xy in ((i, s // 8), (i, s * 2 - s // 8), (s // 8, i), (s * 2 - s // 8, i)):
                d.ellipse((xy[0] - 9, xy[1] - 9, xy[0] + 9, xy[1] + 9), fill=0)
    mask = mask.resize((s, s), Image.LANCZOS)
    ph = Image.fromarray(crop).convert("RGBA")
    bord = Image.new("RGBA", (s + 2 * pad, s + 2 * pad), (255, 255, 255, 0))
    big = mask.resize((s + 2 * pad, s + 2 * pad), Image.LANCZOS)
    wb = Image.new("RGBA", bord.size, (255, 255, 255, 255)); wb.putalpha(big); bord.alpha_composite(wb)
    ph.putalpha(mask); bord.alpha_composite(ph, (pad, pad))
    return np.array(bord)


def cutout(photo_rgba, size):
    """Outline a supplied transparent cutout, never guess a person's boundary."""
    if photo_rgba.ndim != 3 or photo_rgba.shape[2] != 4:
        raise ValueError("cutout needs an RGBA image with a transparent background")
    alpha = photo_rgba[..., 3]
    if alpha.min() == 255 or alpha.max() == 0:
        raise ValueError("cutout needs both visible pixels and a transparent background")
    ys, xs = np.nonzero(alpha > 0)
    crop = photo_rgba[ys.min():ys.max()+1, xs.min():xs.max()+1]
    h, w = crop.shape[:2]; scale = size / max(h, w)
    crop = cv2.resize(crop, (max(1, round(w*scale)), max(1, round(h*scale))), interpolation=cv2.INTER_AREA)
    pad = max(3, int(size / 36))
    layer = np.zeros((crop.shape[0]+4*pad, crop.shape[1]+4*pad, 4), np.uint8)
    layer[..., :3] = 255
    a = np.pad(crop[..., 3], 2*pad)
    layer[..., 3] = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*pad+1, 2*pad+1)))
    T.alpha_over_rgba(layer, crop, 2*pad, 2*pad)
    return layer


def hero_text(txt, style, accent, light, dark, size):
    if style == "plaque":
        w = T.render_word(txt, FONT_MAIN, size, fill=light, stroke=0)
        h, ww = w.shape[:2]; padx, pady = int(size * 0.45), int(size * 0.28)
        box = T.rounded_rect(ww + 2 * padx, h + 2 * pady, int(size * 0.25), accent)
        border = Image.fromarray(box); ImageDraw.Draw(border).rounded_rectangle((4, 4, box.shape[1] - 5, box.shape[0] - 5), int(size * 0.22), outline=(255, 255, 255, 255), width=4)
        box = np.array(border); T.alpha_over_rgba(box, w, padx, pady); return box
    if style == "sticker":   # hollow letters: cream fill, accent outline, hard offset shadow
        return T.render_word(txt, FONT_MAIN, size, fill=light, stroke=max(6, size // 9), stroke_fill=accent, shadow=(size // 14, size // 14, 0, dark, 255))
    return T.render_word(txt, FONT_CALLI, int(size * 1.15), fill=light, stroke=0, shadow=(0, 0, max(14, size // 3), light, 200))


def streaks(frame, t, n=3):
    ov = np.zeros(frame.shape, np.float32); H, W = frame.shape[:2]
    for i in range(n):
        ph = (t * 0.07 + i / n) % 1.0
        x0 = -0.2 * W + ph * 1.4 * W; ang = np.deg2rad(-58 + 6 * i)
        L = H * 0.9; p0 = (int(x0), int(H * (0.15 + 0.3 * i))); p1 = (int(x0 + L * np.cos(ang) * 0.5), int(p0[1] + L * np.sin(ang) * 0.5))
        cv2.line(ov, p0, p1, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.circle(ov, p1, 5, (255, 255, 255), -1, cv2.LINE_AA)
    ov = cv2.GaussianBlur(ov, (0, 0), 3) * 1.6 + ov * 0.6
    return np.clip(frame.astype(np.float32) + ov, 0, 255).astype(np.uint8)


def plan(lyrics, beats, scene_beats=4, intro_beats=0):
    """Event list on the beat grid: phrase i lands on beat intro+i. Scenes are scene_beats long. One breather beat after the last
    phrase, then the outro (2 beats). Returns dict with events, scenes, total duration."""
    period = float(np.median(np.diff(beats))) if len(beats) > 1 else 0.55
    b = list(beats[:]) 
    while len(b) < intro_beats + len(lyrics) + 4:
        b.append(b[-1] + period)
    ev = [{"t": float(b[intro_beats + i]), "text": s, "scene": i // scene_beats} for i, s in enumerate(lyrics)]
    t_breath = float(b[intro_beats + len(lyrics)]); t_out = float(b[intro_beats + len(lyrics) + 1])
    return {"events": ev, "period": period, "t_breather": t_breath, "t_outro": t_out, "total": t_out + 2 * period + 0.4,
            "t_first": float(b[intro_beats])}


def lyric(audio_path, lyrics_file, photos, out, size=(720, 720), fps=24, bpm=None, handle="@01worldagency",
          scene_beats=4, intro_beats=0, seed=3, progress=None, music_db=0.0, sfx=False, sfx_dir=None, sfx_db=-3.0, photo_treatment="auto"):
    if photo_treatment not in ("auto", "cutout"):
        raise ValueError("photo_treatment must be auto or cutout")
    prog = progress or Progress()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    W, H = size
    lyrics = read_lyrics(lyrics_file)
    bad = Q.check_glyphs("".join(lyrics) + handle, FONT_MAIN) + Q.check_glyphs("".join(lyrics), FONT_CALLI)
    if bad:
        raise ValueError("these characters are missing from the fonts, fix the lyric file first: " + "".join(sorted(set(bad))))
    a = A.load_audio(audio_path, mono=False)
    if bpm:
        step = 60.0 / bpm; beats = np.arange(0, len(a) / A.SR, step); est = float(bpm)
    else:
        est, beats = A.estimate_beats(a)
    pl = plan(lyrics, np.asarray(beats), scene_beats, intro_beats)
    total = pl["total"]
    ph_files = list_photos(photos)
    imgs, cutouts = [], []
    for p in ph_files:
        im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
        if im is None:
            raise ValueError(f"cannot read photo: {p}")
        if photo_treatment == "cutout":
            if im.ndim != 3 or im.shape[2] != 4:
                raise ValueError(f"cutout needs transparent RGBA photos: {p}")
            rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
            cutouts.append(cutout(rgba, int(min(W, H) * 0.42)))
        imgs.append(cv2.cvtColor(im, cv2.COLOR_BGRA2RGB if im.ndim == 3 and im.shape[2] == 4 else cv2.COLOR_BGR2RGB))
    n_scenes = max(e["scene"] for e in pl["events"]) + 1
    scenes = []
    for sc in range(n_scenes):
        im = imgs[sc % len(imgs)]
        bgc, light, dark = palette_from(im)
        accent = bgc if sc % 3 == 0 else tuple(int(x) for x in np.array(dark) * 0.6 + np.array(bgc) * 0.4)
        hero = HERO_STYLES[sc % len(HERO_STYLES)]
        if hero != "plaque":
            accent = tuple(int(x) for x in np.array(bgc) * 0.8)
        scenes.append({"bg": make_bg(W, H, bgc, sc % 3), "bgc": bgc, "light": light, "dark": dark, "accent": accent, "hero": hero,
                       "photo": cutouts[sc % len(cutouts)] if photo_treatment == "cutout" else treat(im, TREATMENTS[sc % len(TREATMENTS)], int(min(W, H) * 0.42), accent), "pos": rng.uniform(0.0, 1.0, 2)})
    texts = {}
    sz = int(min(W, H) * 0.14)
    for i, e in enumerate(pl["events"]):
        s = scenes[e["scene"]]
        texts[i] = hero_text(e["text"], s["hero"], s["accent"], s["light"], s["dark"], sz)
    sig = T.render_word(handle, FONT_MAIN, int(min(W, H) * 0.07), fill=(255, 255, 255))
    ev = pl["events"]; times = [e["t"] for e in ev]

    def frame_fn(t):
        if t >= pl["t_outro"]:
            fr = np.zeros((H, W, 3), np.uint8); k = min(1, (t - pl["t_outro"]) / 0.5)
            T.place_center(fr, sig, W // 2, H // 2, opacity=k); return fr
        i = max(0, int(np.searchsorted(times, t, side="right")) - 1)
        e = ev[i]; s = scenes[e["scene"]]
        if t >= pl["t_breather"]:                 # breather: one empty beat, no text, no photo
            fr = s["bg"].copy(); return streaks(fr, t)
        fr = s["bg"].copy()
        # Static framing: no automatic drift, rotation, scale pop or camera move.
        px = int(W * (0.30 + 0.4 * (e["scene"] % 2)))
        py = int(H * (0.38 + 0.12 * s["pos"][1]))
        T.place_center(fr, s["photo"], px, py)
        slot = [(0.5, 0.78), (0.42, 0.18), (0.6, 0.55), (0.35, 0.7)][i % 4]
        wl = min(texts[i].shape[1], W * 0.95)
        cx = float(np.clip(W * slot[0], wl / 2 + 6, W - wl / 2 - 6))
        T.place_center(fr, texts[i], int(cx), int(H * slot[1]))
        return streaks(fr, t)

    tmp = Path(out).with_suffix(".silent.mp4")
    from .engine import encode_frames
    encode_frames(frame_fn, total, W, H, fps, tmp, prog)
    # audio: cut/pad the song to the video length with a short fade-out, then mux
    n = int(total * A.SR); mono_a = A.fit(A.to_stereo(a), n) if hasattr(A, "fit") else a[:n]
    fade = int(0.4 * A.SR); mono_a = mono_a.copy(); mono_a[-fade:] *= np.linspace(1, 0, fade)[:, None]
    sfx_log = None
    if sfx or sfx_dir:
        from .sfx import SfxBank
        bank = SfxBank(sfx_dir); ev_list = []; used = []
        first = {}
        for e in pl["events"]:
            first.setdefault(e["scene"], e["t"])
        for i, e in enumerate(pl["events"]):
            g = sfx_db
            snd, nm = bank.get("pop"); ev_list.append((e["t"], snd, g - 13)); used.append(("pop", nm))
            if first[e["scene"]] == e["t"] and e["scene"] > 0:          # scene change: riser ends on it, whoosh just before, thump on it
                r, nr = bank.get("riser"); ev_list.append((max(0.0, e["t"] - len(r) / A.SR), r, g - 13)); used.append(("riser", nr))
                w, nw = bank.get("whoosh"); ev_list.append((max(0.0, e["t"] - 0.06), w, g - 11)); used.append(("whoosh", nw))
                th, nt = bank.get("thump"); ev_list.append((e["t"], th, g - 10)); used.append(("thump", nt))
        st, ns = bank.get("stinger"); ev_list.append((pl["t_outro"], st, g - 10)); used.append(("stinger", ns))
        mono_a = A.mix_tracks(total, music=mono_a, sfx_events=ev_list, music_db=0.0, duck=False)
        sfx_log = {"events": len(ev_list), "library": bank.used(), "files_used": sorted({n for _, n in used})}
    wav = Path(out).with_suffix(".wav"); A.save_wav(wav, mono_a * (10 ** (music_db / 20)))
    A.loudnorm_mux(tmp, wav, out)
    for p in (tmp, wav):
        try: p.unlink()
        except OSError: pass
    return {"out": str(out), "duration": round(total, 2), "bpm": round(est, 1), "phrases": len(lyrics), "scenes": n_scenes,
            "beats_used": len(pl["events"]), "sfx": sfx_log, "period_s": round(pl["period"], 3), "first_beat_s": round(pl["t_first"], 2)}
