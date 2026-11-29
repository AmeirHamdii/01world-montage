"""Story mode: idea or script -> scenes with voiceover, visuals, captions, music, SFX."""
from __future__ import annotations
import json, os, re, time, urllib.request
from pathlib import Path
import numpy as np
from .common import CACHE, load_brand, log, Progress
from . import audio as A, tts, stock, cards, captions, fx, plan
from . import textfx as T
from .cards import Brand
from .sources import FootageSource, ImageSource
from .engine import PRESETS, MOODS, encode_frames, _finalize, _write_srt


def idea_to_script(idea: str, brand_name="01 World", n_scenes=6):
    """Turn an idea into a scene list. Uses an OpenAI-compatible LLM if O1M_LLM_URL/O1M_LLM_KEY are set,
    otherwise a plain hook/problem/solution/proof/call structure around the idea text (write a real script for best results)."""
    url, key = os.environ.get("O1M_LLM_URL"), os.environ.get("O1M_LLM_KEY")
    if url and key:
        body = {"model": os.environ.get("O1M_LLM_MODEL", "gpt-4o-mini"), "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": (
                    f"اكتب سيناريو ريل قصير بالعامية المصرية عن: {idea}. الشركة: {brand_name}. "
                    f"رجّع JSON فقط بالشكل {{\"scenes\":[{{\"say\":\"...\",\"visual\":\"stock:english words | numbers:30% | bars:20,40,80 | 3d:cube | list:a;b;c | logo\"}}]}} "
                    f"من {n_scenes} مشاهد، كل جملة قصيرة، أول مشهد هوك قوي، آخر مشهد دعوة للتواصل.")}]}
        req = urllib.request.Request(url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            data = json.loads(urllib.request.urlopen(req, timeout=60).read())
            sc = json.loads(data["choices"][0]["message"]["content"])["scenes"]
            return {"scenes": sc, "source": "llm"}
        except Exception as e:
            log(f"LLM script failed, using template: {e}")
    idea = idea.strip().rstrip(".؟?!")
    scenes = [
        {"say": f"{idea}؟ خلّيني أوريك في دقيقة.", "visual": "3d:cube"},
        {"say": "أغلب الناس بتبدأ من غير خطة، وبتضيع وقت وفلوس.", "visual": "bars:80,60,40,20"},
        {"say": "الحل إنك تبدأ بفكرة واضحة، وتبنيها خطوة بخطوة.", "visual": "list:فكرة واضحة;خطة بسيطة;تنفيذ مستمر"},
        {"say": f"ده بالظبط اللي بنعمله في {brand_name}.", "visual": "stock"},
        {"say": "تعالى نبني فكرتك سوا.", "visual": "logo"},
    ]
    return {"scenes": scenes, "source": "template"}


def parse_script(text_or_path):
    """Accept YAML/JSON file, or plain text where each non-empty line is a scene."""
    p = Path(str(text_or_path))
    raw = p.read_text(encoding="utf-8") if p.exists() and p.is_file() else str(text_or_path)
    s = raw.strip()
    if p.suffix.lower() in (".yaml", ".yml") or s.startswith(("scenes:", "title:", "voice:", "style:")):
        import yaml
        d = yaml.safe_load(s)
    elif s.startswith("{"):
        d = json.loads(s)
    else:
        d = {"scenes": [{"say": ln.strip()} for ln in s.splitlines() if ln.strip() and not ln.startswith("#")]}
    for sc in d["scenes"]:
        if isinstance(sc, str):
            d["scenes"][d["scenes"].index(sc)] = {"say": sc}
    return d


AUTO_ROT = ["3d:cube", "stock", "bars", "3d:torus", "stock", "3d:octa"]


def build_visual(spec, scene, idx, W, H, br, cache_objs):
    """Return (card, credit, kind)."""
    say = scene.get("say", "")
    spec = (spec or "auto").strip()
    kind, _, arg = spec.partition(":")
    kind = kind.lower()
    if kind == "auto":
        say_nb = re.sub(r"[٠0]\s*[١1]", " ", say)  # "01 World" is the name, not a statistic
        num = T.parse_number(say_nb)
        if num is not None and num >= 2 and re.search(r"\d|[٠-٩]", say_nb):
            m = re.search(r"[\d٠-٩][\d٠-٩.,]*", say)
            suffix = "%" if ("%" in say or "٪" in say or "في المية" in say or "بالمية" in say) else ""
            return cards.make_card("numbers", W, H, br, "", value=num, suffix=suffix), None, "numbers"
        q = stock.extract_query(say)
        if q:
            kind, arg = "stock", q
        else:
            kind, _, arg = AUTO_ROT[idx % len(AUTO_ROT)].partition(":")
            if kind == "stock":
                kind = "3d"; arg = ["cube", "torus", "octa"][idx % 3]
    if kind == "stock":
        q = arg or stock.extract_query(say)
        res = stock.find(q, scene.get("prefer", "image")) if q else None
        if res:
            so = FootageSource(res["path"]) if res["kind"] == "video" else ImageSource(res["path"])
            cache_objs.append(so)
            return cards.StockCard(W, H, br, src=so, dir=1 if idx % 2 == 0 else -1), res["credit"], "stock"
        return cards.make_card("3d", W, H, br, scene.get("title", ""), mesh=["cube", "torus", "octa"][idx % 3]), None, "3d"
    if kind in ("image", "video", "footage"):
        so = ImageSource(arg) if kind == "image" else FootageSource(arg.split("@")[0])
        cache_objs.append(so)
        return cards.StockCard(W, H, br, src=so, dir=1 if idx % 2 == 0 else -1), "own media", kind
    if kind == "numbers":
        num = T.parse_number(arg) or 0
        return cards.make_card("numbers", W, H, br, scene.get("title", ""), value=num, suffix="%" if "%" in arg else ""), None, "numbers"
    if kind == "bars":
        vals = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", arg)] or [30, 55, 80, 100]
        return cards.make_card("bars", W, H, br, scene.get("title", ""), values=vals, labels=[str(i + 1) for i in range(len(vals))]), None, "bars"
    if kind == "list":
        items = [x.strip() for x in re.split(r"[;|]", arg) if x.strip()]
        return cards.make_card("list", W, H, br, scene.get("title", ""), items=items), None, "list"
    if kind == "3d":
        return cards.make_card("3d", W, H, br, scene.get("title", ""), mesh=arg if arg in ("cube", "torus", "octa") else "cube"), None, "3d"
    if kind == "logo":
        return cards.make_card("logo", W, H, br, scene.get("title", "")), None, "logo"
    if kind == "floatcards":
        return cards.make_card("floatcards", W, H, br, arg or scene.get("title", "")), None, "floatcards"
    if kind == "kinetic":
        return cards.make_card("kinetic", W, H, br, scene.get("title", arg or say)), None, "kinetic"
    return cards.make_card("3d", W, H, br, "", mesh="cube"), None, "3d"


TRANS = ["whip", "slide", "zoom", "glitch", "crossfade", "wipe"]


def make_story(script, out, style="hormozi", voice=tts.DEFAULT_VOICE, rate="+0%", music="auto", music_db=-17, outro=True,
               cta=None, preset="tiktok", brand_file=None, sfx=True, progress=None, seed=3, crf=20, title=None, idea=None, quality=None):
    prog = progress if isinstance(progress, Progress) else Progress(progress)
    t0 = time.time()
    br = Brand(load_brand(brand_file))
    W, H, fps, _ = PRESETS.get(preset, PRESETS["tiktok"])
    from . import looks
    quality, W, H, crf, x264 = looks.apply_quality(quality, W, H, load_brand(brand_file))
    d = idea_to_script(idea, br.b["name"]) if (idea and not script) else parse_script(script)
    scenes = d["scenes"]
    voice = d.get("voice", voice)
    style = d.get("style", style)
    music = d.get("music", music)
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    if outro and not any(str(s.get("visual", "")).startswith("logo") for s in scenes):
        scenes = scenes + [{"say": cta or "", "visual": "logo", "hold": 2.4, "outro": True}]
    objs, timeline, voice_parts, words, credits, events = [], [], [], [], [], []
    t = 0.0
    for i, sc in enumerate(scenes):
        prog(f"scene {i+1}/{len(scenes)}", i / len(scenes))
        say = sc.get("say", "").strip()
        if say:
            au, ws = tts.synth(say, sc.get("voice", voice), sc.get("rate", rate))
            vdur = len(au) / A.SR
        else:
            au, ws, vdur = None, [], 0.0
        lead = 0.12 if i else 0.2
        hold = float(sc.get("hold", 0.45 if not sc.get("outro") else 2.4))
        dur = max(lead + vdur + hold, 1.6)
        card, credit, kind = build_visual(sc.get("visual"), sc, i, W, H, br, objs)
        if credit:
            credits.append(credit)
        timeline.append({"a": t, "b": t + dur, "card": card, "kind": kind})
        if au is not None:
            voice_parts.append((t + lead, au))
            for w in ws:
                words.append({"w": w["w"], "start": t + lead + w["start"], "end": t + lead + w["end"]})
        if i > 0:
            events.append((t - 0.12, "whoosh", -15))
        if kind == "numbers":
            events.append((t + lead + 0.1, "ding", -14))
        if kind == "logo":
            events.append((t + 0.9, "impact", -11))
            events.append((t - 0.6, "riser", -17))
        t += dur
    total = t
    n = int(total * A.SR)
    vo = np.zeros((n, 2), np.float32)
    for off, au in voice_parts:
        i = int(off * A.SR)
        seg = A.to_stereo(au)[: n - i]
        vo[i:i + len(seg)] += seg
    mus, beats = (A._music_cached if False else None), None
    from .engine import _music_for
    mus, beats = _music_for(style, music, total)
    matte = None
    cap = captions.make_style(style, words, W, H, br.b, None) if words else None
    vig = T.vignette(W, H, 0.2)
    tr_d = 0.36
    kinds = [TRANS[(i + seed) % len(TRANS)] for i in range(len(timeline))]

    def scene_frame(sc, t_):
        return sc["card"].get(max(t_ - sc["a"], 0), sc["b"] - sc["a"])

    def frame_fn(tt):
        k = next((i for i, s in enumerate(timeline) if s["a"] <= tt < s["b"]), len(timeline) - 1)
        sc = timeline[k]
        frame = scene_frame(sc, tt)
        if k + 1 < len(timeline) and tt > sc["b"] - tr_d / 2:
            p = (tt - (sc["b"] - tr_d / 2)) / tr_d
            frame = fx.transition(frame, scene_frame(timeline[k + 1], tt), p, kinds[k + 1])
        elif k > 0 and tt < sc["a"] + tr_d / 2:
            p = 0.5 + (tt - sc["a"]) / tr_d
            frame = fx.transition(scene_frame(timeline[k - 1], tt), frame, p, kinds[k])
        frame = (frame.astype(np.float32) * vig).astype(np.uint8)
        if cap and sc["kind"] != "logo":
            cap.pre(frame, tt)
            cap.draw(frame, tt)
        return frame

    mix = A.mix_tracks(total, vo, mus, events if sfx else [], music_db=music_db)
    tmpv = CACHE / f"sv-{int(time.time()*1000)}.mp4"
    encode_frames(frame_fn, total, W, H, fps, tmpv, prog, crf, x264)
    prog("mux and normalise")
    _finalize(tmpv, mix, out)
    tmpv.unlink(missing_ok=True)
    for o in objs:
        if hasattr(o, "close"):
            o.close()
    srt = out.with_suffix(".srt")
    if words:
        _write_srt(words, srt)
    if credits:
        out.with_suffix(".credits.txt").write_text("\n".join(sorted(set(credits))), encoding="utf-8")
    return {"output": str(out), "duration": round(total, 2), "scenes": len(scenes), "style": style, "voice": voice,
            "size": f"{W}x{H}", "srt": str(srt) if words else None, "credits": sorted(set(credits)),
            "script_source": d.get("source", "user"), "render_seconds": round(time.time() - t0, 1),
            "transcript": " ".join(w["w"] for w in words)}
