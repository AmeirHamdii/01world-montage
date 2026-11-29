"""Highlight finder: pick the best 20-45 s moments of a long video and cut each into a captioned 9:16 reel."""
from __future__ import annotations
import re
from pathlib import Path
import numpy as np
from . import audio as A
from .common import CACHE, ffmpeg, run, log
from .plan import phrase_breaks

HOOK_AR = ("سر", "الحقيقة", "مفاجأة", "غلطة", "ليه", "إزاي", "اكتشف", "أخطر", "أكبر", "أول", "مستحيل", "الغريب", "لكن", "بس")
HOOK_EN = ("secret", "truth", "mistake", "why", "how", "never", "biggest", "first", "but", "surprising", "actually")


def _score(words, a, b, env, env_t, mono_total):
    ws = [w for w in words if w["start"] >= a and w["end"] <= b]
    if len(ws) < 8:
        return -1, {}
    dur = b - a
    density = len(ws) / dur                                    # words per second
    seg = env[(env_t >= a) & (env_t < b)]
    energy = float(np.std(seg) / (np.mean(seg) + 1e-6)) if len(seg) else 0   # dynamic delivery
    txt = " ".join(w["w"] for w in ws[:12])
    first = ws[0]["w"]
    hook = 1.0 if ("?" in txt or "؟" in txt or re.search(r"\d", txt) or any(h in txt for h in HOOK_AR + HOOK_EN)) else 0.0
    nums = sum(1 for w in ws if re.search(r"\d", w["w"]))
    gaps = [ws[i + 1]["start"] - ws[i]["end"] for i in range(len(ws) - 1)]
    dead = sum(g for g in gaps if g > 1.2) / dur                 # long pauses are boring
    end_ok = 1.0 if ws[-1]["w"][-1:] in ".!?؟" else 0.4
    score = 2.0 * min(density, 3.2) / 3.2 + 1.2 * min(energy, 1.5) / 1.5 + 1.5 * hook + 0.15 * min(nums, 4) + 0.6 * end_ok - 3.0 * dead
    return score, {"density": round(density, 2), "energy": round(energy, 2), "hook": hook, "numbers": nums, "dead_air": round(dead, 2)}


def find_highlights(video, words, count=5, min_len=20, max_len=45):
    mono = A.load_audio(video, mono=True) if hasattr(A, "load_audio") else None
    hop = 0.1
    n = int(len(mono) / A.SR / hop)
    env = np.array([np.sqrt(np.mean(mono[int(i * hop * A.SR):int((i + 1) * hop * A.SR)] ** 2)) for i in range(n)])
    env_t = np.arange(n) * hop
    total = len(mono) / A.SR
    breaks = [0.0] + phrase_breaks(words, gap=0.35) + [total]
    cands = []
    for i, a in enumerate(breaks):
        for b in breaks[i + 1:]:
            if b - a > max_len:
                break
            if b - a >= min_len:
                s, info = _score(words, a, b, env, env_t, total)
                if s > 0:
                    cands.append({"start": round(a, 2), "end": round(b, 2), "score": round(s, 3), **info})
    cands.sort(key=lambda c: -c["score"])
    picked = []
    for c in cands:
        if all(c["end"] <= p["start"] or c["start"] >= p["end"] for p in picked):
            picked.append(c)
        if len(picked) >= count:
            break
    return sorted(picked, key=lambda c: c["start"])


def cut_clip(video, a, b, out):
    run([ffmpeg(), "-y", "-v", "error", "-ss", f"{a:.2f}", "-to", f"{b:.2f}", "-i", str(video), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-c:a", "aac", "-b:a", "160k", str(out)])
    return out


def make_highlights(video, out_dir, words=None, count=5, min_len=20, max_len=45, lang="ar", progress=None, **reel_kw):
    """Returns a list of {start,end,score,output,...}. `words` = [{w,start,end}] reviewed text (recommended for Arabic)."""
    from . import api
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    if words is None:
        words = api.transcribe(video, lang)["words"]
    picks = find_highlights(video, words, count, min_len, max_len)
    results = []
    for i, c in enumerate(picks, 1):
        clip = cut_clip(video, c["start"], c["end"], out_dir / f"clip{i}_src.mp4")
        cw = [{**w, "start": round(w["start"] - c["start"], 3), "end": round(w["end"] - c["start"], 3)} for w in words if c["start"] <= w["start"] and w["end"] <= c["end"]]
        res = api.reel(str(clip), str(out_dir / f"highlight{i}.mp4"), lang=lang, words_override=cw, progress=progress, **reel_kw)
        results.append({**c, "output": res["output"], "transcript": res.get("transcript")})
        clip.unlink(missing_ok=True)
    return results
