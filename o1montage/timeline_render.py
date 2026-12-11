"""Render a timeline document (see timeline.py) to a video file with one ffmpeg call.

Video: tracks stack with V1 at the bottom, a black base fills gaps. Audio: audio tracks plus the sound of video clips, mixed, muted tracks skipped.
Clip speed changes picture and sound together. Nothing in the existing features calls this module."""
from __future__ import annotations
from pathlib import Path
import re, subprocess
from . import timeline as T
from .common import ffmpeg, run, has_audio


def _atempo(sp):
    """atempo only accepts 0.5 to 2.0 per stage, so chain stages for anything outside."""
    parts = []
    while sp > 2.0 + 1e-9:
        parts.append("atempo=2.0"); sp /= 2.0
    while sp < 0.5 - 1e-9:
        parts.append("atempo=0.5"); sp /= 0.5
    parts.append(f"atempo={sp:.6f}")
    return ",".join(parts)


def _kf_expr(points, default, tv="on/FPS") -> str:
    """A straight-line expression through the keyframes, with the first and last values held outside them."""
    pts = sorted(([float(t), float(v)] for t, v in (points or [])), key=lambda p: p[0])
    if not pts:
        return f"{float(default):.6f}"
    if len(pts) == 1:
        return f"{pts[0][1]:.6f}"
    expr = f"{pts[-1][1]:.6f}"
    for (ta, va), (tb, vb) in reversed(list(zip(pts, pts[1:]))):
        span = max(1e-6, tb - ta)
        seg = f"({va:.6f}+({vb - va:.6f})*(({tv}-{ta:.6f})/{span:.6f}))"
        expr = f"if(lt({tv},{tb:.6f}),{seg},{expr})"
    return f"if(lt({tv},{pts[0][0]:.6f}),{pts[0][1]:.6f},{expr})"


def _mask_expr(shape, w, h, feather) -> str:
    """Distance to the shape's edge, turned into a 0..255 alpha with a soft edge."""
    cx, cy = w / 2.0, h / 2.0
    if shape == "circle":
        d = f"hypot((X-{cx:.1f})/{w / 2.0:.1f},(Y-{cy:.1f})/{h / 2.0:.1f})"
    elif shape == "pill":
        r = w / 2.0
        d = (f"hypot(abs(X-{cx:.1f}),max(0,abs(Y-{cy:.1f})-{max(0.0, h / 2.0 - r):.1f}))/{r:.1f}")
    else:
        r = 0.16 * min(w, h)
        d = (f"hypot(max(0,abs(X-{cx:.1f})-{w / 2.0 - r:.1f}),max(0,abs(Y-{cy:.1f})-{h / 2.0 - r:.1f}))/{r:.1f}")
    soft = max(0.002, float(feather))
    return f"255*clip((1-({d}))/{soft:.4f},0,1)"


def mask_png(shape, w, h, feather, invert, cache_dir) -> Path:
    """Write (once) the alpha mask for a shape as a grayscale PNG, drawn by ffmpeg itself."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    tag = f"{shape}-{w}x{h}-{float(feather):.4f}-{int(bool(invert))}"
    out = cache_dir / f"mask-{tag}.png"
    if out.is_file():
        return out
    a = _mask_expr(shape, w, h, feather)
    if invert:
        a = f"255-({a})"
    run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s={w}x{h}",
         "-vf", f"format=gray,geq=lum='{a}'", "-frames:v", "1", str(out)])
    return out


def _wheels(c) -> str:
    """Per-channel lift/gain/gamma as one lutrgb: out = 255*(lift + (gain-lift)*pow(v/255, 1/gamma))."""
    wh = c.get("wheels") or {}
    if not wh:
        return ""
    parts = []
    for ch in ("r", "g", "b"):
        l = float((wh.get("lift") or {}).get(ch, 0.0))
        g = float((wh.get("gain") or {}).get(ch, 1.0))
        gm = float((wh.get("gamma") or {}).get(ch, 1.0))
        if abs(l) < 1e-9 and abs(g - 1.0) < 1e-9 and abs(gm - 1.0) < 1e-9:
            continue
        parts.append(f"{ch}='clip(255*({l:.4f}+({g:.4f}-{l:.4f})*pow(val/255,{1.0 / gm:.6f})),0,255)'")
    return f"lutrgb={':'.join(parts)}," if parts else ""


SLOG3_TO_LINEAR = "0.19*pow(10,({v}*1023-420)/261.5)-0.01"


def _transfer(c) -> str:
    """S-Log3 to Rec.709: the documented S-Log3 inverse, then the BT.709 OETF, per channel."""
    if c.get("transfer") != "slog3":
        return ""
    parts = []
    for ch in ("r", "g", "b"):
        lin = f"clip({SLOG3_TO_LINEAR.format(v='val/255')},0,1)"
        enc = f"if(gte({lin},0.018),1.099*pow({lin},0.45)-0.099,4.5*({lin}))"
        parts.append(f"{ch}='clip(255*({enc}),0,255)'")
    return f"lutrgb={':'.join(parts)},"


def _secondary(c) -> str:
    """One colour band corrected on its own, through ffmpeg's huesaturation with that band's flag."""
    s = c.get("secondary") or {}
    if not s:
        return ""
    flag = T._SECONDARY_FLAG.get(s.get("band"), "a")
    return (f"huesaturation=colors={flag}:hue={float(s.get('hue', 0)):.3f}:saturation={float(s.get('saturation', 0)):.4f}:"
            f"intensity={float(s.get('intensity', 0)):.4f}:strength={float(s.get('strength', 100)):.1f},")


def _curve(c) -> str:
    """The luma curve as ffmpeg's curves filter: three handles between the fixed ends."""
    cv = c.get("curve") or {}
    if not cv:
        return ""
    s = float(cv.get("shadows", 0.25)); m = float(cv.get("mid", 0.5)); h = float(cv.get("high", 0.75))
    return f"curves=all='0/0 0.25/{s:.4f} 0.5/{m:.4f} 0.75/{h:.4f} 1/1',"


def _grade(c) -> str:
    """Brightness, contrast and saturation through eq; warmth through colorbalance. A flat grade adds nothing."""
    g = c.get("grade") or {}
    if not g:
        return ""
    out = []
    b, ct, sa = float(g.get("brightness", 0.0)), float(g.get("contrast", 1.0)), float(g.get("saturation", 1.0))
    if abs(b) > 1e-9 or abs(ct - 1.0) > 1e-9 or abs(sa - 1.0) > 1e-9:
        out.append(f"eq=brightness={b:.3f}:contrast={ct:.3f}:saturation={sa:.3f}")
    warm = float(g.get("warmth", 0.0))
    if abs(warm) > 1e-9:
        # colorchannelmixer is the one that actually moves a neutral grey; colorbalance cancels it out on midtones
        out.append(f"colorchannelmixer=rr={1.0 + warm * 0.12:.3f}:bb={1.0 - warm * 0.12:.3f}")
    return "".join(f"{f}," for f in out)


def _chroma(c) -> str:
    """A colorkey on the clip's picture, so the track below shows through the flat colour."""
    ch = c.get("chroma") or {}
    if not ch:
        return ""
    col = T.CHROMA_COLORS.get(ch.get("color"), "0x00FF00")
    return f"colorkey={col}:{float(ch.get('similarity', 0.12)):.4f}:{float(ch.get('blend', 0.05)):.4f},"


def _eq_chain(c) -> str:
    """Three bands: low shelf at 120 Hz, a mid bell at 1 kHz, a high shelf at 6 kHz. Flat bands are skipped."""
    eq = c.get("eq") or {}
    out = []
    low, mid, high = float(eq.get("low", 0) or 0), float(eq.get("mid", 0) or 0), float(eq.get("high", 0) or 0)
    if abs(low) > 1e-9:
        out.append(f"bass=g={low:.2f}:f=120")
    if abs(mid) > 1e-9:
        out.append(f"equalizer=f=1000:t=q:w=1:g={mid:.2f}")
    if abs(high) > 1e-9:
        out.append(f"treble=g={high:.2f}:f=6000")
    return "".join(f"{f}," for f in out)


def build(doc: dict, out, crf=20) -> list:
    bad = T.check(doc)
    if bad:
        raise T.TimelineError("invalid timeline: " + "; ".join(bad[:3]))
    dur = T.duration(doc)
    if dur <= 0:
        raise T.TimelineError("the timeline is empty")
    s = doc["settings"]
    w, h, fps = s["w"], s["h"], s["fps"]
    inputs, vf, af, vlabels, alabels = [], [], [], [], []
    per_track = {}
    tracks = {t["id"]: t for t in doc["tracks"]}
    vorder = [t["id"] for t in doc["tracks"] if t["kind"] == "video"]
    clips = sorted(doc["clips"], key=lambda c: (vorder.index(c["track"]) if c["track"] in vorder else 99, c["start"]))
    # a dissolve: the outgoing clip runs `dur` longer from its source, and the incoming one fades in over its first `dur`
    fade_in = {}                       # cid -> seconds of alpha ramp at the head
    tail = {}                          # cid -> extra seconds drawn past the clip end
    for c in clips:
        nxt = T.xfade_pair(doc, c["id"])
        if nxt is not None:
            d = float(c["xfade"]["dur"])
            tail[c["id"]] = d
            fade_in[nxt["id"]] = d
    for c in clips:
        m = doc["media"][c["media"]]
        t = tracks[c["track"]]
        i = len(inputs)
        inputs.append((m, c))
        if t["kind"] == "video":
            if m["kind"] == "image":
                vf.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps},"
                          f"format=yuva420p,{_transfer(c)}{_grade(c)}{_wheels(c)}{_secondary(c)}{_curve(c)}{_chroma(c)}trim=duration={T.clip_len(c):.6f},setpts=PTS-STARTPTS+{c['start']:.6f}/TB,format=yuva420p[v{i}]")
                vlabels.append((i, c))
            elif m["kind"] == "video":
                kf = c.get("kf") or {}
                if kf.get("scale") or kf.get("x") or kf.get("y"):
                    # animated: the frame is drawn at the export size and zoompan scales it from there, so a push-in
                    # never starts from a half-size picture (that made every zoomed clip softer than a plain one)
                    z = _kf_expr(kf.get("scale"), 1.0, f"on/{float(fps):.6f}")
                    vf.append(f"[{i}:v]trim=start={c['in']:.6f}:end={c['out'] + tail.get(c['id'], 0.0) * float(c['speed']):.6f},setpts=(PTS-STARTPTS)/{c['speed']:.6f},"
                              f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                              f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black@0,setsar=1,fps={fps},format=yuva420p,"
                              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={fps},"
                              f"setpts=PTS-STARTPTS+{c['start']:.6f}/TB,format=yuva420p[v{i}]")
                else:
                    vf.append(f"[{i}:v]trim=start={c['in']:.6f}:end={c['out'] + tail.get(c['id'], 0.0) * float(c['speed']):.6f},setpts=(PTS-STARTPTS)/{c['speed']:.6f}+{c['start']:.6f}/TB,"
                              f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps},format=yuva420p,"
                              + _transfer(c)
                              + _grade(c)
                              + _wheels(c)
                              + _secondary(c)
                              + _curve(c)
                              + _chroma(c)
                              + (f"fade=t=in:st={c['start']:.6f}:d={fade_in[c['id']]:.6f}:alpha=1," if c["id"] in fade_in else "")
                              + f"trim=duration={T.clip_len(c) + tail.get(c['id'], 0.0):.6f}[v{i}]")
                vlabels.append((i, c))
        if m["kind"] in ("video", "audio") and not t["muted"] and has_audio(m["path"]):
            ms = int(round(c["start"] * 1000))
            lvl = (c.get("gain", 0.0) or 0.0)          # the track level is applied once, on the track mix
            fi, fo = c.get("fade_in", 0.0) or 0.0, c.get("fade_out", 0.0) or 0.0
            ln = T.clip_len(c)
            af.append(f"[{i}:a]atrim=start={c['in']:.6f}:end={c['out']:.6f},asetpts=PTS-STARTPTS,{_atempo(c['speed'])},"
                      f"aformat=sample_rates=48000:channel_layouts=stereo,"
                      + (f"volume={lvl:.2f}dB," if abs(lvl) > 1e-9 else "")
                      + _eq_chain(c)
                      + ("afftdn=nr=12:nf=-30," if c.get("denoise") else "")
                      + (f"afade=t=in:st=0:d={fi:.6f}," if fi > 1e-9 else "")
                      + (f"afade=t=out:st={max(0.0, ln - fo):.6f}:d={fo:.6f}," if fo > 1e-9 else "")
                      + f"adelay={ms}|{ms}[a{i}]")
            alabels.append(i)
            per_track.setdefault(c["track"], []).append(i)
    # one grayscale mask per shape used, added as an extra input after the media
    masks = {}
    for c in clips:
        mk = c.get("mask") or {}
        if mk and c["track"] in vorder:
            masks[c["id"]] = mask_png(mk["shape"], w, h, mk.get("feather", 0.05), mk.get("invert", False),
                                      Path(out).parent / "masks")
    mask_index = {}
    nxt_i = len(inputs)
    for cid, path in masks.items():
        mask_index[cid] = nxt_i
        nxt_i += 1
    cmd = [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error"]
    for m, c in inputs:
        if m["kind"] == "image":
            cmd += ["-loop", "1", "-t", f"{T.clip_len(c):.6f}"]
        cmd += ["-i", str(m["path"])]
    for path in masks.values():
        cmd += ["-loop", "1", "-i", str(path)]
    chain = list(vf) + list(af)
    chain.append(f"color=c=black:s={w}x{h}:r={fps}:d={dur:.6f},format=yuva420p[base0]")
    prev = "base0"
    for n, (i, c) in enumerate(vlabels):
        kf = c.get("kf") or {}
        if kf.get("x") or kf.get("y"):
            tv = f"(t-{c['start']:.6f})"
            x = _kf_expr(kf.get("x"), 0.0, tv)
            y = _kf_expr(kf.get("y"), 0.0, tv)
            pos = f":x='{x}':y='{y}'"
        else:
            pos = ""
        end = T.clip_end(c) + tail.get(c["id"], 0.0)
        src = f"v{i}"
        if c["id"] in mask_index:
            chain.append(f"[{src}][{mask_index[c['id']]}:v]alphamerge[m{i}]")
            src = f"m{i}"
        chain.append(f"[{prev}][{src}]overlay=eof_action=pass:format=auto{pos}:enable='between(t,{c['start']:.6f},{end:.6f})'[base{n + 1}]")
        prev = f"base{n + 1}"
    chain.append(f"[{prev}]format=yuv420p[vout]")
    if alabels:
        # one mix per track, so the track level and the ducking act on the whole track
        labels = {}
        for tid, idxs in per_track.items():
            g = float(tracks[tid].get("gain", 0.0) or 0.0)
            tail = f"volume={g:.2f}dB" if abs(g) > 1e-9 else "anull"
            if len(idxs) == 1:
                chain.append(f"[a{idxs[0]}]{tail}[t{tid}]")
            else:
                mix_in = "".join(f"[a{i}]" for i in idxs)
                chain.append(f"{mix_in}amix=inputs={len(idxs)}:normalize=0,{tail}[t{tid}]")
            labels[tid] = f"t{tid}"
        voices = [tid for tid in per_track if tracks[tid].get("role") == "voice"]
        ducked = [tid for tid in per_track if float(tracks[tid].get("duck", 0.0) or 0.0) < -0.01]
        if voices and ducked:
            if len(voices) == 1:
                key = f"[t{voices[0]}]"
            else:
                chain.append("".join(f"[t{v}]" for v in voices)
                             + f"amix=inputs={len(voices)}:normalize=0[vsum]")
                key = "[vsum]"
            chain.append(key + f"asplit={len(ducked)}" + "".join(f"[vk{n}]" for n in range(len(ducked))))
            for n, tid in enumerate(ducked):
                depth = abs(float(tracks[tid].get("duck", 0.0) or 0.0))
                ratio = max(2.0, min(20.0, 2.0 ** (depth / 6.0)))     # -12 dB -> about 4:1, -18 dB -> 8:1
                chain.append(f"[t{tid}][vk{n}]sidechaincompress=threshold=0.05:ratio={ratio:.1f}:attack=15:release=300:"
                             f"makeup=1[td{tid}]")
                labels[tid] = f"td{tid}"
        mix = "".join(f"[{lab}]" for lab in labels.values())
        chain.append(f"{mix}amix=inputs={len(labels)}:normalize=0:duration=longest,apad,atrim=duration={dur:.6f}[aout]")
    else:
        chain.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur:.6f}[aout]")
    cmd += ["-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.6f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    return cmd


def render(doc: dict, out) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    run(build(doc, out))
    return out


def waveform(doc: dict, cid, out, seconds=2.0) -> str:
    """Write a luma waveform of the clip's picture as a PNG (ffmpeg's own waveform filter)."""
    c = T.clip_of(doc, cid)
    m = doc["media"][c["media"]]
    if m.get("kind") not in ("video", "image"):
        raise T.TimelineError("a waveform needs a picture clip")
    span = max(0.1, min(T.clip_len(c), float(seconds)))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{c['in']:.6f}", "-t", f"{span:.6f}",
         "-i", str(m["path"]), "-vf", "waveform=mode=column:components=1:envelope=0,format=rgb24",
         "-frames:v", "1", str(out)])
    return str(out)


def scopes(doc: dict, cid, seconds=2.0) -> dict:
    """Measure a clip's picture the way ffmpeg does: luma and chroma min/avg/max, plus a 16-bin luma histogram."""
    c = T.clip_of(doc, cid)
    m = doc["media"][c["media"]]
    if m.get("kind") not in ("video", "image"):
        raise T.TimelineError("scopes need a picture clip")
    span = max(0.1, min(T.clip_len(c), float(seconds)))
    stat = subprocess_run([ffmpeg(), "-hide_banner", "-nostats", "-ss", f"{c['in']:.6f}", "-t", f"{span:.6f}",
                           "-i", str(m["path"]), "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-"])
    vals = {}
    for key in ("YMIN", "YAVG", "YMAX", "UMIN", "UAVG", "UMAX", "VMIN", "VAVG", "VMAX", "SATAVG", "SATMAX"):
        got = re.findall(rf"signalstats\.{key}=([0-9.]+)", stat)
        if got:
            vals[key.lower()] = round(float(got[-1]), 2)
    raw = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", f"{c['in']:.6f}", "-t", f"{span:.6f}",
                          "-i", str(m["path"]), "-vf", "scale=64:64,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    bins = [0] * 16
    for b in raw:
        bins[min(15, b * 16 // 256)] += 1
    total = sum(bins) or 1
    return {"seconds": round(span, 3), "frames": len(raw) // (64 * 64), **vals,
            "histogram": [round(b / total, 4) for b in bins]}


def lufs(path) -> float:
    """Integrated loudness of a file in LUFS (ffmpeg's EBU R128 meter). -inf when there is no sound."""
    import re
    from .common import run
    p = subprocess_run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s*(-?[0-9.]+|-inf)\s*LUFS", p)
    if not m:
        return float("-inf")
    v = m[-1]
    return float("-inf") if v == "-inf" else float(v)


def subprocess_run(cmd) -> str:
    import subprocess
    r = subprocess.run(cmd, capture_output=True, text=True)
    return (r.stderr or "") + (r.stdout or "")


def render_measured(doc: dict, out) -> dict:
    """Render and report the integrated loudness of the result, so a mix can be checked against -14 LUFS."""
    out = render(doc, out)
    return {"output": str(out), "lufs": lufs(out)}


def clip_ab(doc: dict, cid, out_dir, seconds=6.0) -> dict:
    """Two short listens of one clip: the raw sound, and the same range with its level, fades, EQ and denoise."""
    c = T.clip_of(doc, cid)
    m = doc["media"][c["media"]]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    span = min(T.clip_len(c), float(seconds))
    length = max(0.2, span * float(c.get("speed", 1.0)))

    def one(with_fx, tag):
        d = T.new(160, 120, 10)
        mid = T.add_media(d, m["path"], "audio" if m["kind"] == "image" else m["kind"], m["dur"])
        new = T.add_clip(d, "A1", mid, 0.0, c["in"], c["in"] + length, speed=c.get("speed", 1.0))
        if with_fx:
            fi = min(float(c.get("fade_in", 0) or 0), span / 2)
            fo = min(float(c.get("fade_out", 0) or 0), span / 2)
            T.set_clip_audio(d, new, gain=c.get("gain", 0.0), fade_in=fi, fade_out=fo)
            T.set_clip_fx(d, new, eq=c.get("eq"), denoise=c.get("denoise"))
        return str(render(d, out_dir / f"{tag}.mp4"))

    return {"before": one(False, "before"), "after": one(True, "after"), "seconds": round(span, 3)}


TARGET_LUFS = -14.0
DELIVERY_RANGE = (-15.0, -13.0)


def deliver(doc: dict, out) -> dict:
    """Render, measure, and land inside the -15..-13 LUFS delivery window (fixing the mix once if it is outside)."""
    out = Path(out)
    first = render_measured(doc, out)
    before = first["lufs"]
    if DELIVERY_RANGE[0] <= before <= DELIVERY_RANGE[1]:
        return {"output": first["output"], "lufs": before, "before": before, "ok": True, "fixed": False}
    fixed = out.with_name(out.stem + "-delivered.mp4")
    run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(out),
         "-af", f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(fixed)])
    after = lufs(fixed)
    return {"output": str(fixed), "lufs": after, "before": before, "fixed": True,
            "ok": DELIVERY_RANGE[0] <= after <= DELIVERY_RANGE[1]}
