"""In-repo editing agent: idea or story in, finished reel out (script, scenes, voice, captions, cuts, QA).
Uses any OpenAI-compatible LLM when configured (see llm.py); otherwise local rules and the template script."""
from __future__ import annotations
import json, re, time
from pathlib import Path
from .. import looks, captions
from ..common import log
from . import llm

SKILL_DIR = Path(__file__).parent / "skills"
VOICES = ["egypt-male", "egypt-female", "saudi-male", "saudi-female", "uae-male", "uae-female", "english-male", "english-female"]
MUSICS = ["auto", "none", "hype", "chill", "cinematic"]
VISUAL_RE = re.compile(r"^(stock(:.+)?|numbers:.+|bars:.+|list:.+|3d:(cube|torus|octa)|logo|kinetic|floatcards(:.+)?|image:.+|video:.+)$")


def skills_text():
    return "\n\n".join(p.read_text(encoding="utf-8") for p in sorted(SKILL_DIR.glob("*.md")))


def _system():
    return ("You are the editing agent of 01 World Montage, an expert short-form video editor and Egyptian Arabic scriptwriter. "
            "Follow these skills exactly.\n\n" + skills_text() + "\n\nReturn JSON only.")


def _user(idea, n, lang, has_video):
    return json.dumps({
        "task": "plan a reel", "idea": idea, "scenes": n, "language": lang, "has_raw_video": has_video,
        "allowed": {"style": captions.STYLES, "voice": VOICES, "music": MUSICS, **looks.describe()},
        "schema": {"title": "str", "style": "one allowed", "voice": "one allowed", "music": "one allowed", "pacing": "one allowed",
                   "zoom_style": "one allowed", "transitions": "one allowed", "hook": "short title", "cta": "short call to action",
                   "stickman": "OPTIONAL stickman commands (see stickman skill), or empty",
                   "scenes": [{"say": "voiceover line", "visual": "per visual-direction skill", "title": "optional on-card title"}]}}, ensure_ascii=False)


def _local_plan(idea, n):
    from ..story import idea_to_script
    t = idea.lower()
    style, pacing, zoom, trans, music = "hormozi", "balanced", "none", "pro", "auto"
    if any(k in t for k in ("giveaway", "challenge", "مسابقة", "تحدي", "هدية")):
        style, pacing, trans, music = "mrbeast", "hyper", "energetic", "hype"
    elif any(k in t for k in ("قصة", "story", "brand", "هوية", "حلم")):
        style, pacing, zoom, trans, music = "cinematic", "relaxed", "none", "smooth", "cinematic"
    elif any(k in t for k in ("ai", "تقنية", "app", "تطبيق", "3d")):
        style = "motion3d"
    elif re.search(r"\d+\s*%|\d{2,}", idea):
        style = "numbers"
    sc = idea_to_script(idea, n_scenes=n)
    return {"title": idea[:40], "style": style, "voice": "egypt-male", "music": music, "pacing": pacing, "zoom_style": zoom,
            "transitions": trans, "hook": None, "cta": None, "scenes": sc["scenes"], "_source": sc.get("source", "template")}


def _validate(p, notes):
    """Repair anything the model got wrong; never let an invalid value reach the engine."""
    def pick(key, allowed, default):
        v = p.get(key)
        if v not in allowed:
            if v is not None:
                notes.append(f"{key} '{v}' not allowed, using {default}")
            p[key] = default
    pick("style", captions.STYLES, "hormozi"); pick("voice", VOICES, "egypt-male"); pick("music", MUSICS, "auto")
    pick("pacing", list(looks.PACING), "balanced"); pick("zoom_style", list(looks.ZOOM_STYLES), "none")
    pick("transitions", list(looks.TRANSITIONS), "mixed")
    scenes = []
    for s in p.get("scenes") or []:
        s = {"say": s} if isinstance(s, str) else dict(s)
        say = (s.get("say") or "").strip()
        if not say:
            continue
        if len(say) > 200:
            notes.append("a scene line was longer than 200 characters and was cut at a sentence end")
            say = re.split(r"(?<=[.!؟?])\s", say)[0][:200]
        v = (s.get("visual") or "stock").strip()
        if not VISUAL_RE.match(v):
            notes.append(f"visual '{v[:30]}' not valid, using stock")
            v = "stock"
        s["say"], s["visual"] = say, v
        scenes.append(s)
    if len(scenes) < 2:
        raise ValueError("plan has fewer than 2 usable scenes")
    for a, b in zip(scenes, scenes[1:]):  # never repeat a visual type back to back
        if a["visual"].split(":")[0] == b["visual"].split(":")[0] == "3d":
            b["visual"] = "kinetic"
    p["scenes"] = scenes
    sm = (p.get("stickman") or "").strip() if isinstance(p.get("stickman"), str) else ""
    p["stickman"] = ""
    if sm:
        try:
            from .. import stickman as SK
            SK.parse_commands(sm)
            p["stickman"] = sm
        except Exception as e:
            notes.append(f"stickman commands not valid, skipped: {e}")
    return p


def plan_only(idea, scenes=6, lang="ar", has_video=False, use_llm=True):
    notes = []
    src = "local"
    p = None
    if use_llm and llm.available():
        try:
            p = llm.chat_json(_system(), _user(idea, scenes, lang, has_video))
            src = "llm"
        except Exception as e:
            notes.append(f"LLM failed ({type(e).__name__}), used local rules")
    if p is None:
        p = _local_plan(idea, scenes)
        src = "local:" + p.pop("_source", "template")
    p = _validate(p, notes)
    p["_source"], p["_notes"] = src, notes
    return p


def _glyph_check(plan):
    from .. import qa
    text = " ".join(s["say"] for s in plan["scenes"])
    return qa.check_glyphs(text, "NotoKufiArabic-Black.ttf")


def produce(idea, out=None, video=None, scenes=6, lang="ar", quality="standard", preset="tiktok", transcript=None,
            use_llm=True, progress=None, workdir=None):
    """Idea in, finished reel out. With `video`, edits that footage using the planned looks; without, builds a story."""
    from .. import api
    import yaml
    t0 = time.time()
    plan = plan_only(idea, scenes, lang, bool(video), use_llm)
    bad = _glyph_check(plan) if lang == "ar" else []
    if bad:
        plan["_notes"].append(f"characters missing from the caption font: {bad[:10]}")
    wd = Path(workdir or (Path(out).parent if out else Path.cwd() / "agent-projects")) / f"project-{int(time.time())}"
    wd.mkdir(parents=True, exist_ok=True)
    out = out or str(wd / "reel.mp4")
    (wd / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    script = {"voice": plan["voice"], "style": plan["style"], "music": plan["music"], "scenes": plan["scenes"]}
    (wd / "script.yaml").write_text(yaml.safe_dump(script, allow_unicode=True, sort_keys=False), encoding="utf-8")
    attempts = []
    for attempt in range(2):
        try:
            if video:
                res = api.reel(video, out, style=plan["style"], lang=lang, music=plan["music"], hook=plan.get("hook"), cta=plan.get("cta"),
                               pacing=plan["pacing"], zoom_style=plan["zoom_style"], transitions=plan["transitions"], quality=quality,
                               preset=preset, transcript=transcript,
                               seed=3 + attempt, progress=progress, music_db=-17 - 3 * attempt)
            else:
                res = api.story(str(wd / "script.yaml"), None, out, style=plan["style"], voice=plan["voice"], music=plan["music"],
                                cta=plan.get("cta"), quality=quality, preset=preset, seed=3 + attempt, progress=progress, music_db=-17 - 3 * attempt)
        except Exception as e:
            attempts.append({"attempt": attempt + 1, "error": f"{type(e).__name__}: {e}"})
            continue
        q = api.qa(res["output"], transcript=" ".join(s["say"] for s in plan["scenes"]) if lang == "ar" else None)
        fails = [c for c in q["checks"] if not c["pass"] and c.get("severity") == "fail"]
        attempts.append({"attempt": attempt + 1, "qa_ok": q["ok"], "fails": [c["check"] for c in fails]})
        if q["ok"] or not fails:
            break
    if plan.get("stickman") and attempts and "error" not in attempts[-1]:
        try:
            from .. import stickman as SK
            so = str(Path(out).with_name(Path(out).stem + "-stickman.mp4"))
            SK.overlay(out, so, plan["stickman"])
            import os
            os.replace(so, out)
            plan["_notes"].append("stickman overlay added")
        except Exception as e:
            plan["_notes"].append(f"stickman overlay failed, reel left without it: {type(e).__name__}: {e}")
    report = {"output": out, "project": str(wd), "plan_source": plan["_source"], "notes": plan["_notes"], "style": plan["style"],
              "looks": {k: plan[k] for k in ("pacing", "zoom_style", "transitions", "music", "voice")}, "scenes": len(plan["scenes"]),
              "attempts": attempts, "qa": q if attempts and "error" not in attempts[-1] else None, "seconds": round(time.time() - t0, 1),
              "not_checked": ["audio was measured (loudness, peak, silence), not listened to"]}
    (wd / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return report
