"""High-level functions shared by the CLI and the MCP server."""
from __future__ import annotations
import json, os, time
from pathlib import Path
from .common import CACHE, ROOT, load_brand, slug, has_audio, media_duration, ffmpeg
from . import captions

OUT_DIR = Path(os.environ.get("O1M_OUT", Path.home() / "01world-output"))


def _out(path, default_name):
    p = Path(path) if path else OUT_DIR / default_name
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def reel(video, out=None, **kw):
    from . import engine
    out = _out(out, f"reel-{slug(Path(video).stem)}-{int(time.time())}.mp4")
    res = engine.make_reel(video, out, **kw)
    return res


def story(script=None, idea=None, out=None, **kw):
    from . import story as S
    out = _out(out, f"story-{int(time.time())}.mp4")
    return S.make_story(script, out, idea=idea, **kw)


def qa(video, **kw):
    from . import qa as Q
    return Q.run_qa(video, **kw)


def verify(video, **kw):
    from . import qa as Q
    return Q.verify(video, **kw)


def styles():
    return [{"name": n, "description": captions.STYLE_INFO[n]} for n in captions.STYLES]


def tts_say(text, out=None, voice="egypt-male", rate="+0%"):
    from . import tts, audio
    au, words = tts.synth(text, voice, rate)
    out = _out(out, f"voice-{int(time.time())}.wav")
    audio.save_wav(out, au)
    return {"output": str(out), "duration": round(len(au) / audio.SR, 2), "words": words}


def transcribe(video, lang="ar", model="small"):
    from . import asr
    w16 = CACHE / f"tr-{int(time.time()*1000)}.wav"
    from .common import run
    run([ffmpeg(), "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(w16)])
    words = asr.transcribe(w16, lang, model)
    w16.unlink(missing_ok=True)
    return {"text": " ".join(w["w"] for w in words), "words": words}


def stock_search(query, prefer="image"):
    from . import stock
    q = stock.extract_query(query) or query
    r = stock.find(q, prefer)
    return None if not r else {**r, "path": str(r["path"]), "query_used": q}


def thumbnail(video, out=None, at=None, title=None, brand_file=None):
    """Grab a strong frame (sharpest of several) and add a big title."""
    import cv2, numpy as np
    from . import textfx as T
    from .cards import Brand
    br = Brand(load_brand(brand_file))
    cap = cv2.VideoCapture(str(video))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cands = [int(at * cap.get(cv2.CAP_PROP_FPS))] if at is not None else list(np.linspace(n * 0.1, n * 0.8, 12).astype(int))
    best, bs = None, -1
    for i in cands:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, fr = cap.read()
        if ok:
            sc = cv2.Laplacian(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
            if sc > bs:
                best, bs = fr, sc
    cap.release()
    rgb = cv2.cvtColor(best, cv2.COLOR_BGR2RGB)
    if title:
        H, W = rgb.shape[:2]
        s = W / 1080
        ws = title.split()
        lines = [title] if len(title) <= 14 else [" ".join(ws[:(len(ws) + 1) // 2]), " ".join(ws[(len(ws) + 1) // 2:])]
        layer = T.vstack_rgba([T.render_word(l, br.display, int(130 * s), fill=br.sand, stroke=int(12 * s), stroke_fill=br.ink,
                                             shadow=(0, int(8 * s), int(6 * s), (0, 0, 0), 0.6)) for l in lines], gap=int(6 * s))
        if layer.shape[1] > W * 0.92:
            f = W * 0.92 / layer.shape[1]
            layer = cv2.resize(layer, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        T.place_center(rgb, layer, W / 2, H * 0.78)
    out = _out(out, f"thumb-{int(time.time())}.jpg")
    cv2.imwrite(str(out), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return {"output": str(out)}


def preview_styles(out=None, text="أهلاً بيكم في ٠١ وورلد", W=540, H=960, brand_file=None):
    """One PNG showing all seven caption styles on the brand background."""
    import cv2, numpy as np
    from . import textfx as T
    from .cards import Brand, animated_bg
    br = Brand(load_brand(brand_file))
    ws = text.split()
    words = [{"w": w, "start": i * 0.4, "end": i * 0.4 + 0.38} for i, w in enumerate(ws)]
    words[-1]["w"] = words[-1]["w"]
    tiles = []
    for name in captions.STYLES:
        wd = [dict(w) for w in words]
        if name == "numbers":
            wd = [{"w": "زيادة", "start": 0.0, "end": 0.38}, {"w": "٣٠", "start": 0.4, "end": 0.78}, {"w": "في", "start": 0.8, "end": 1.1}, {"w": "المية", "start": 1.1, "end": 1.5}]
        cap = captions.make_style(name, wd, W, H, br.b, None)
        t = wd[min(2, len(wd) - 1)]["start"] + 0.9 if name != "numbers" else 1.2
        fr = animated_bg(W, H, 1.0, br, "grid")
        person = np.zeros((H, W, 3), np.uint8)
        cv2.ellipse(person, (W // 2, int(H * 0.62)), (int(W * 0.30), int(H * 0.40)), 0, 0, 360, (140, 110, 90), -1)
        cv2.circle(person, (W // 2, int(H * 0.40)), int(W * 0.14), (200, 160, 130), -1)
        mask = person.any(axis=2)
        fr[mask] = person[mask]
        cap.pre(fr, t)
        # make the stylised placeholder person stay in front for 'behind'
        cap.draw(fr, t)
        cv2.putText(fr, name, (14, 36), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(fr)
    sheet = np.hstack(tiles[:4])
    row2 = np.hstack(tiles[4:] + [np.zeros_like(tiles[0])])
    img = np.vstack([sheet, row2])
    out = _out(out, "caption-styles.png")
    cv2.imwrite(str(out), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    return {"output": str(out)}


def doctor():
    import importlib, platform, shutil
    from PIL import features
    rep = {"python": platform.python_version(), "os": platform.platform(), "checks": []}

    def add(n, ok, d=""):
        rep["checks"].append({"check": n, "ok": bool(ok), "detail": d})

    try:
        add("ffmpeg", True, ffmpeg())
    except Exception as e:
        add("ffmpeg", False, str(e))
    for mod in ("numpy", "cv2", "PIL", "scipy", "yaml", "fontTools", "edge_tts", "faster_whisper", "mediapipe"):
        try:
            importlib.import_module(mod)
            add(mod, True)
        except Exception as e:
            add(mod, False, str(e)[:80])
    add("arabic shaping (raqm/HarfBuzz)", features.check("raqm"), "needed so Arabic letters join")
    from .common import FONTS
    add("bundled fonts", (FONTS / "NotoKufiArabic-Black.ttf").exists(), str(FONTS))
    try:
        from . import tts
        a, w = tts.synth("اختبار", "egypt-male")
        add("voiceover (edge-tts, internet)", len(a) > 1000, f"{len(w)} words")
    except Exception as e:
        add("voiceover (edge-tts, internet)", False, str(e)[:120])
    rep["ok"] = all(c["ok"] for c in rep["checks"] if c["check"] not in ("mediapipe", "voiceover (edge-tts, internet)"))
    return rep
