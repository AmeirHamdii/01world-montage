"""Rendering engine: reel (raw video -> publish-ready) and story (idea/script -> scenes)."""
from __future__ import annotations
import json, math, re, subprocess, time
from pathlib import Path
import numpy as np
import cv2

from .common import (ffmpeg, run, log, load_brand, hex2rgb, has_audio, media_duration, CACHE, Progress,
                     ease_out_cubic, slug)
from . import motion as MO
from . import looks
from . import audio as A
from . import asr, stock, plan, fx, captions, cards
from . import textfx as T
from .sources import FootageSource, ImageSource, render_view, render_fit, pick_layout, face_track, apply_color_grade
from .cards import Brand

MOODS = {"hormozi": ("hype", 108), "mrbeast": ("hype", 120), "behind": ("hype", 104), "podcast": ("chill", 88),
         "cinematic": ("cinematic", 76), "motion3d": ("hype", 112), "numbers": ("chill", 100)}
PRESETS = {  # name: (w, h, fps, max_seconds)
    "tiktok": (1080, 1920, 30, 600), "shorts": (1080, 1920, 30, 60), "reels": (1080, 1920, 30, 90),
    "square": (1080, 1080, 30, 600), "landscape": (1920, 1080, 30, 3600), "preview": (540, 960, 24, 600),
}


# ---------------------------------------------------------------------------------------------------
def encode_frames(frame_fn, duration, W, H, fps, out_path, progress: Progress, crf=20, preset="veryfast"):  # preset = x264 speed
    n = int(round(duration * fps))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-an", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(n):
            fr = frame_fn(i / fps)
            if fr.shape[0] != H or fr.shape[1] != W:
                fr = cv2.resize(fr, (W, H))
            p.stdin.write(np.ascontiguousarray(fr).tobytes())
            if i % 15 == 0:
                progress("render", i / max(n, 1))
        p.stdin.close()
        err = p.stderr.read().decode("utf-8", "replace")
        if p.wait() != 0:
            raise RuntimeError("ffmpeg encode failed: " + err[-800:])
    finally:
        if p.poll() is None:
            p.kill()


def _write_srt(words, path, max_words=6):
    ch = captions.chunk_words(words, max_words, 40, 0.5)
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    lines = []
    for i, c in enumerate(ch, 1):
        lines += [str(i), f"{ts(words[c[0]]['start'])} --> {ts(words[c[-1]]['end'] + 0.1)}", " ".join(words[j]["w"] for j in c), ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def _music_for(style, music, duration, mood=None, bpm=None):
    """Return (stereo music or None, beats array)."""
    if music in (None, "none", "off"):
        return None, None
    if music == "auto" or music in ("hype", "chill", "cinematic"):
        m, b = MOODS.get(style, ("chill", 100))
        if music in ("hype", "chill", "cinematic"):
            m = music
        arr = A.synth_music(duration + 1, bpm or b, m)
        return arr, np.arange(0, duration + 1, 60.0 / (bpm or b))
    a = A.load_audio(music)
    bpm_est, beats = A.estimate_beats(a)
    if len(a) < int((duration + 1) * A.SR):  # loop
        reps = int(np.ceil((duration + 1) * A.SR / max(len(a), 1)))
        a = np.vstack([a] * reps)
    return a[: int((duration + 1) * A.SR)], beats


def _finalize(video_noaudio, mix, out_path, lufs=-14):
    wav = CACHE / f"mix-{int(time.time()*1000)}.wav"
    A.save_wav(wav, mix)
    A.loudnorm_mux(video_noaudio, wav, out_path, lufs)
    wav.unlink(missing_ok=True)


# ===================================================================================================
def map_words(words_src, keep, starts, sdur, to_new):
    """Move words from source time to the cut timeline. A word that starts up to 0.35 s before a kept span (recognition timing is loose at the edges) snaps to that span's start; words inside removed silence are returned in `dropped`."""
    words, dropped = [], []
    for w in words_src:
        n0, n1 = to_new(w["start"] + 1e-4), to_new(min(w["end"], sdur))
        if n0 is None:
            near = [(a_ - w["start"], a_, st) for (a_, b_), st in zip(keep, starts) if 0 < a_ - w["start"] <= 0.35 and w["end"] > a_ + 0.05]
            if near:
                n0 = min(near)[2]; n1 = to_new(min(w["end"], sdur))
        if n0 is None:
            dropped.append(w)
            continue
        words.append({"w": w["w"], "start": n0, "end": n1 if n1 is not None and n1 > n0 else n0 + 0.2})
    return words, dropped


def _write_caption_review(words, out):
    """Stop before burning machine Arabic captions: write the words for a person to read and correct."""
    base = Path(str(out)).with_suffix("")
    srt, js = Path(str(base) + ".review.srt"), Path(str(base) + ".review.words.json")
    def ts(x):
        ms = int(round(x * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    rows, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 5 or w["w"].endswith((".", "؟", "?", "!", "،", ",")):
            rows.append(cur); cur = []
    if cur: rows.append(cur)
    srt.write_text("\n".join(f"{i}\n{ts(r[0]['start'])} --> {ts(r[-1]['end'])}\n{' '.join(x['w'] for x in r)}\n" for i, r in enumerate(rows, 1)), encoding="utf-8")
    js.write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    raise asr.CaptionReviewRequired(
        "ARABIC CAPTION REVIEW REQUIRED. Speech recognition gets many colloquial Arabic words wrong, so nothing was rendered.\n"
        f"  1) read {srt}\n  2) fix the words in {js} (keep start/end), then run again with --words-json {js} (MCP: words_override)\n"
        "  or accept the machine text as it is with --confirm-captions (MCP: confirm_captions=true). Never publish captions you have not read.",
        srt=str(srt), words=str(js))


def make_reel(video, out, style="hormozi", lang="ar", music="auto", music_db=-17, hook=None, cta=None, handle=None,
              lower_third=None, broll="auto", sfx=True, silence=True, reframe="face", preset="tiktok", whisper="auto", confirm_captions=False,
              transcript=None, align="auto", hook_style="pop", echo="none", hl_box="none", cap_x=None, cap_y=None, cap_positions=None, cap_motion="none", cap_motion_dur=0.25, cap_behind=False, cap_guides=False, cap_tilt=None, cap_skew=None, cap_persp=None, cap_tilt_motion=None, cap_tilts=None, cap_preset="none", cap_anim="none", cap_anim_dur=0.3, lut=None, lut_strength=1.0, bg_mode="none", bg_color="#0B4F5C", bg_color2="#071C22", bg_image=None, bg_blur=28, audio_add=None, bg_remove_note=None, anime_look=0.0, anime_morph=None, anime_palette="neon", anime_night=False, emphasis=(), progress_bar=True, progress_color=None, progress_height=None, progress_pos="bottom", progress_track=0.28, reframe_mode="auto", look=None, stickers=None, auto_stickers=False, brand_file=None, denoise=False, max_seconds=None,
              grade=True, stock_prefer="image", seed=3, pacing=None, zoom_style=None, transitions=None, quality=None, no_zoom=False, no_zoom_ranges=(), overrides=None, words_override=None, progress=None, keep_work=False, crf=20):
    if look:
        looks.check("look", look, looks.LOOKS)
        lk = looks.LOOKS[look]
        if style == "hormozi":
            style = lk["style"]
        pacing = pacing or lk["pacing"]; zoom_style = zoom_style or lk["zoom_style"]; transitions = transitions or lk["transitions"]
    prog = progress if isinstance(progress, Progress) else Progress(progress)
    t_start = time.time()
    br = Brand(load_brand(brand_file))
    W, H, fps, pmax = PRESETS.get(preset, PRESETS["tiktok"])
    quality, W, H, crf, x264 = looks.apply_quality(quality, W, H, br.b)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    src = FootageSource(video)
    audio_ok = has_audio(video)
    prog("analyse audio")
    voice = A.load_audio(video) if audio_ok else np.zeros((int(src.duration * A.SR), 2), np.float32)
    mono = voice.mean(axis=1)
    sdur = len(voice) / A.SR if audio_ok else src.duration
    intervals = A.speech_intervals(mono) if audio_ok else []
    if silence and intervals:
        keep = [list(i) for i in intervals]
        keep[0][0] = max(0.0, keep[0][0] - 0.05)
        keep[-1][1] = min(sdur, keep[-1][1] + 0.25)
    else:
        keep = [[0.0, sdur]]
    # cap length
    cap = max_seconds or pmax
    acc, capped = 0.0, []
    for a, b in keep:
        if acc + (b - a) > cap:
            b = a + (cap - acc)
        if b - a > 0.05:
            capped.append([a, b])
        acc += b - a
        if acc >= cap:
            break
    keep = capped
    starts, c = [], 0.0
    for a, b in keep:
        starts.append(c)
        c += b - a
    total = c

    def to_new(ts):
        for (a, b), s in zip(keep, starts):
            if a - 1e-6 <= ts <= b + 1e-6:
                return s + (ts - a)
        return None

    def to_src(t):
        for (a, b), s in zip(reversed(keep), reversed(starts)):
            if t >= s - 1e-9:
                return a + min(t - s, b - a)
        return keep[0][0]

    # words
    prog("transcribe")
    if words_override is not None:
        words_src = words_override
    elif transcript:
        ttxt = Path(transcript).read_text(encoding="utf-8") if Path(str(transcript)).exists() else transcript
        words_src = None
        if audio_ok and align != "proportional":
            # use the ASR clock (its text may be wrong, its timing is good) to place the reviewed words
            try:
                w16 = CACHE / f"asr-{int(time.time()*1000)}.wav"
                run([ffmpeg(), "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(w16)])
                clock = asr.transcribe(w16, lang, whisper)
                w16.unlink(missing_ok=True)
                words_src = asr.align_with_asr(ttxt.split(), clock, intervals or None)
                log("caption timing: reviewed transcript placed on the ASR clock" if words_src else "caption timing: ASR clock not trusted, using proportional timing")
            except Exception as e:
                log(f"caption timing: ASR clock unavailable ({e}), using proportional timing")
        if not words_src:
            words_src = asr.align_text(ttxt, intervals or [(0, sdur)])
    elif audio_ok:
        w16 = CACHE / f"asr-{int(time.time()*1000)}.wav"
        run([ffmpeg(), "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(w16)])
        words_src = asr.transcribe(w16, lang, whisper)
        w16.unlink(missing_ok=True)
        if lang in ("ar", "auto"):
            if not confirm_captions:
                _write_caption_review(words_src, out)
            log("WARNING: Arabic captions come from machine speech recognition and may contain wrong words. Read them before publishing.")
    else:
        words_src = []
    words, dropped = map_words(words_src, keep, starts, sdur, to_new)
    if dropped:
        log(f"WARNING: {len(dropped)} caption word(s) start inside a removed-silence span and are NOT shown: "
            + ", ".join(f"{d['w']} @{d['start']:.2f}s" for d in dropped[:8]) + (" ..." if len(dropped) > 8 else "")
            + ". Fix their times in the words file, or render with --keep-silence.")
    words.sort(key=lambda x: x["start"])
    # voice track: concat kept parts with tiny fades
    n_out = int(total * A.SR)
    vo = np.zeros((n_out, 2), np.float32)
    fade = int(0.006 * A.SR)
    for (a, b), s in zip(keep, starts):
        seg = voice[int(a * A.SR):int(b * A.SR)].copy()
        if len(seg) > 2 * fade:
            seg[:fade] *= np.linspace(0, 1, fade)[:, None]
            seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        i = int(s * A.SR)
        vo[i:i + len(seg)] = seg[: n_out - i]
    if audio_ok and denoise:
        tmp_in, tmp_out = CACHE / "dn_in.wav", CACHE / "dn_out.wav"
        A.save_wav(tmp_in, vo)
        run([ffmpeg(), "-y", "-v", "error", "-i", str(tmp_in), "-af", "afftdn=nf=-28,highpass=f=70", "-ar", str(A.SR), str(tmp_out)])
        vo = A.fit(A.load_audio(tmp_out), n_out)
    # music + beats
    prog("music and beats")
    mus, beats = _music_for(style, music, total)
    # plan
    forced = starts[1:]
    brk = br.b if hasattr(br, "b") else {}
    pacing = pacing or brk.get("pacing") or "balanced"
    zoom_style = zoom_style or brk.get("zoom_style") or "none"
    transitions = transitions or brk.get("transitions") or "pro"
    if style in ("cinematic", "podcast") and transitions in ("mixed", "pro"):
        transitions = "clean"
    shots = plan.plan_shots(words, total, beats, forced, seed=seed, style=style, pacing=pacing,
                            zoom_style=zoom_style, transitions=transitions)
    plan.apply_overrides(shots, overrides)
    if no_zoom:
        plan.apply_overrides(shots, {i: {"zoom": "none"} for i in range(len(shots))})
    nz = [tuple(r) for r in (no_zoom_ranges or ())]
    emph = [] if no_zoom else plan.emphasis_times(words, emphasis)
    if zoom_style == "contextual" and not no_zoom:
        emph = sorted(set(emph) | set(plan.energy_peaks(words, voice, A.SR)))
    emph_all = sorted(set(plan.emphasis_times(words, emphasis)) | set(plan.energy_peaks(words, voice, A.SR))) if echo == "emphasis" else []
    emph_amt = {"contextual": 0.04, "creator": 0.04, "gentle": 0.025, "smooth": 0.035, "cinematic": 0.02, "none": 0.0}.get(zoom_style, 0.06)
    # focus tracking
    focus = None
    if reframe == "face":
        prog("reframe")
        try:
            ts_all, fxs, fys = [], [], []
            for (a, b) in keep:
                ts, fx_, fy_ = face_track(src, a, b, 0.5)
                ts_all += list(ts); fxs += list(fx_); fys += list(fy_)
            ts_all, fxs, fys = map(np.array, (ts_all, fxs, fys))
            focus = lambda t_s: (float(np.interp(t_s, ts_all, fxs)), float(np.interp(t_s, ts_all, fys)))
        except Exception as e:
            log(f"face reframe skipped: {e}")
    # b-roll
    brolls = []
    if broll != "off" and words:
        prog("stock b-roll")
        brolls = _plan_broll(words, total, W, H, br, stock_prefer, seed)
    # overlays
    ov = []
    if hook:
        ov.append(cards.HookTitle(hook, 0.05, min(2.8, total * 0.4), W, H, br, hook_style))
    if lower_third:
        nm, _, role = lower_third.partition("|")
        ov.append(cards.LowerThird(nm.strip(), role.strip(), min(1.2, total * 0.2), min(4.6, total * 0.7), W, H, br))
    if cta and total > 5:
        ov.append(cards.CTAEnd(cta, handle if handle is not None else br.b.get("handle", ""), total - 2.4, total, W, H, br))
    if (stickers or auto_stickers) and words:
        from . import stickers as ST
        for sk in ST.pick_stickers(words, stickers, auto_stickers):
            ov.append(ST.Sticker(sk["icon"], sk["start"], sk["end"], W, H))
    if progress_bar:
        ov.append(cards.ProgressBar(total, W, H, br, progress_color, progress_height, progress_pos, progress_track))
    # captions
    matte = None
    if style == "behind" or cap_behind:
        from .matte import try_matte
        matte = try_matte()
    cap = captions.make_style(style, words, W, H, br.b, matte) if words else None
    if cap is not None:
        if hl_box and hl_box != "none":
            cap.hl_box = hl_box
        from .captext import CaptionPlacer
        cap = CaptionPlacer(cap, W, H, cap_x, cap_y, cap_positions, cap_motion, cap_motion_dur,
                            bool(cap_behind and matte is not None), matte, cap_guides,
                            tilt=cap_tilt, skew=cap_skew, persp=cap_persp, tilt_motion=cap_tilt_motion, tilts=cap_tilts, preset=cap_preset, anim=cap_anim, anim_dur=cap_anim_dur)
        if cap_behind and matte is None and style != "behind":
            log("person matte unavailable: caption stays in front of the subject")
    bgx = []
    Background = None
    if bg_mode and bg_mode != "none":
        from .bg import Background
        from .matte import try_matte
        _bm = matte if matte is not None else try_matte()
        if _bm is None:
            log("person matte unavailable: background left unchanged")
        else:
            bgx.append(Background(bg_mode, W, H, bg_color, bg_color2, bg_image, bg_blur, _bm))
    from .anime import AnimeFx
    from .matte import try_matte as _tm
    animx = AnimeFx(anime_look, anime_morph, anime_palette)
    if animx.active and anime_night:
        animx.matte = matte if matte is not None else _tm()
    from . import lut as _L
    _tab = _L.get_lut(lut)

    def _grade(fr):
        fr = apply_color_grade(fr)
        return _L.apply_lut(fr, _tab, lut_strength) if _tab is not None else fr
    vig = T.vignette(W, H, 0.22)
    _f0 = src.get(0.0)
    layout = pick_layout(_f0.shape[1], _f0.shape[0], W, H, reframe_mode)
    log(f"layout: {layout} (source {_f0.shape[1]}x{_f0.shape[0]})")

    def frame_fn(t):
        sh = plan.shot_at(shots, t)
        ts_ = to_src(t)
        bro = next((b for b in brolls if b["a"] <= t < b["b"]), None)
        if bro is not None:
            frame = bro["card"].get(t - bro["a"], bro["b"] - bro["a"])
            k = (t - bro["a"]) / 0.18
            if k < 1:
                frame = fx.flash(frame, 0.5 * (1 - k))
        else:
            orig = src.get(ts_)
            if bgx:
                oh, ow = orig.shape[:2]
                if bgx[0].W != ow or bgx[0].H != oh:
                    bgx[0] = Background(bg_mode, ow, oh, bg_color, bg_color2, bg_image, bg_blur, bgx[0].matte)
                orig = bgx[0].apply(orig, ts_)
            z = plan.zoom_at(sh, t)
            if sh.effect == "settle" and 0 <= t - sh.start < 0.35:
                q = 1 - (t - sh.start) / 0.35
                z *= 1 + 0.025 * q * q * q
            if any(a_ <= t < b_ for a_, b_ in nz):
                z = 1.0
            for et in ([] if any(a_ <= t < b_ for a_, b_ in nz) else emph):
                d = t - et
                if 0 <= d < 0.9:
                    z *= 1 + emph_amt * math.exp(-d / 0.3)
                    break
            fxx, fyy = focus(ts_) if focus else (0.5, 0.45)
            if layout == "fit":
                frame = render_fit(orig, W, H, z, fxx + sh.pan, fyy)
            else:
                frame = render_view(orig, W, H, z, fxx + sh.pan, fyy)
            if grade:
                frame = _grade(frame)
            frame = (frame.astype(np.float32) * vig).astype(np.uint8)
            g_ = MO.echo_gain(t, emph_all, echo) if echo != "none" else 0.0
            if g_ > 0.02:
                prev = []
                for lag in (0.10, 0.20, 0.30):
                    tp = max(t - lag, 0.0)
                    fo = src.get(to_src(tp))
                    fp = render_fit(fo, W, H, 1.0, fxx + sh.pan, fyy) if layout == "fit" else render_view(fo, W, H, 1.0, fxx + sh.pan, fyy)
                    if grade:
                        fp = _grade(fp)
                    prev.append((fp.astype(np.float32) * vig).astype(np.uint8))
                frame = MO.echo(frame, prev[::-1], [g_ * 0.30, g_ * 0.45, g_ * 0.6])
        dt = t - sh.start
        if sh.effect not in ("none", "settle") and 0 <= dt < 0.22:
            if sh.effect == "whip":
                frame = fx.whip(frame, 1 - dt / 0.22)
            elif sh.effect == "flash":
                frame = fx.flash(frame, 1 - dt / 0.22)
            elif sh.effect == "blur":
                frame = fx.softblur(frame, (1 - dt / 0.22) ** 2)
            elif sh.effect == "glitch":
                frame = fx.glitch(frame, 1 - dt / 0.22)
        if animx.active:
            frame = animx(frame, t)
        if cap:
            cap.pre(frame, t)
            cap.draw(frame, t)
        for o in ov:
            if o.start <= t < o.end:
                o.draw(frame, t)
        return frame

    # sfx
    events = []
    if sfx:
        for sh in shots[1:]:
            events.append((sh.start - 0.05, "whoosh" if sh.effect in ("whip", "flash") or not sh.forced else "click", -17))
        for et in emph:
            events.append((et, "pop", -14))
        if hook:
            events.append((0.05, "impact", -12))
        if cta and total > 5:
            events.append((total - 3.0, "riser", -16))
            events.append((total - 2.4, "ding", -14))
        for b in brolls:
            events.append((b["a"] - 0.02, "whoosh", -16))
    mix = A.mix_tracks(total, vo, mus, events, music_db=music_db)
    for it in (audio_add or []):
        it = {"path": it} if isinstance(it, str) else dict(it)
        seg = A.to_stereo(A.load_audio(it["path"])) * 10 ** (float(it.get("db") or -6) / 20)
        i = int(max(0.0, float(it.get("start") or 0)) * A.SR)
        if i < len(mix):
            seg = seg[:len(mix) - i]
            mix[i:i + len(seg)] += seg
    mix = np.clip(mix, -1.5, 1.5)
    tmpv = CACHE / f"v-{int(time.time()*1000)}.mp4"
    encode_frames(frame_fn, total, W, H, fps, tmpv, prog, crf, x264)
    prog("mux and normalise")
    _finalize(tmpv, mix, out)
    tmpv.unlink(missing_ok=True)
    src.close()
    srt = out.with_suffix(".srt")
    if words:
        _write_srt(words, srt)
    credits = [b["credit"] for b in brolls if b.get("credit")]
    if credits:
        out.with_suffix(".credits.txt").write_text("\n".join(sorted(set(credits))), encoding="utf-8")
    res = {"output": str(out), "duration": round(total, 2), "style": style, "size": f"{W}x{H}", "fps": fps,
           "shots": len(shots), "broll": len(brolls), "words": len(words), "removed_silence_s": round(sdur - total, 2),
           "srt": str(srt) if words else None, "render_seconds": round(time.time() - t_start, 1),
           "transcript": " ".join(w["w"] for w in words),
           "timeline": [{"i": i, "start": round(x.start, 2), "end": round(x.end, 2), "zoom": "none" if x.kind == "flat" else x.kind, "effect": x.effect} for i, x in enumerate(shots)],
           "words_timed": [{"w": w["w"], "start": round(w["start"], 2), "end": round(w["end"], 2)} for w in words]}
    return res


def _plan_broll(words, total, W, H, br, prefer, seed):
    brolls, last_end = [], 0.0
    chunks = captions.chunk_words(words, 12, 80, 0.35)
    used_q = set()
    cap_total = total * 0.35
    used = 0.0
    for ch in chunks:
        a, b = words[ch[0]]["start"], words[ch[-1]]["end"]
        if a < 1.6 or b > total - 1.8 or a < last_end + 2.5 or used > cap_total:
            continue
        text = " ".join(words[i]["w"] for i in ch)
        q = stock.extract_query(text)
        if not q or q in used_q:
            continue
        res = stock.find(q, prefer)
        if not res:
            continue
        dur = min(max(b - a, 1.3), 2.8)
        try:
            srcobj = FootageSource(res["path"]) if res["kind"] == "video" else ImageSource(res["path"])
        except Exception as e:
            log(f"b-roll skipped ({e})")
            continue
        card = cards.StockCard(W, H, br, src=srcobj, dir=1 if len(brolls) % 2 == 0 else -1)
        brolls.append({"a": a, "b": a + dur, "card": card, "credit": res["credit"], "query": q})
        used_q.add(q)
        last_end = a + dur
        used += dur
    return brolls
