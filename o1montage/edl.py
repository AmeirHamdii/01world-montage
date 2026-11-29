"""Timeline edit on a finished video: cut, keep, reorder, speed, reverse, freeze. No re-render of captions: the picture and burned-in captions stay as they are.

A segment is a dict: {"a": start_s, "b": end_s, "speed": 1.0, "rev": False, "freeze": 0.0}.
`freeze` > 0 holds the frame at `a` for that many seconds (b is ignored).
The order of the list is the order in the result."""
from __future__ import annotations
import re
from pathlib import Path
from .common import ffmpeg, run, log
from .audio import has_audio

SPEED_MIN, SPEED_MAX = 0.25, 4.0


def parse_seg(txt):
    """'1.5-4' | '1.5-4@2' (2x) | '1.5-4r' (reverse) | '1.5-4@0.5r' | 'f3.2:1.5' (freeze at 3.2 s for 1.5 s)."""
    t = txt.strip()
    m = re.fullmatch(r"f([\d.]+):([\d.]+)", t)
    if m:
        return {"a": float(m.group(1)), "b": float(m.group(1)), "speed": 1.0, "rev": False, "freeze": float(m.group(2))}
    m = re.fullmatch(r"([\d.]+)-([\d.]+)(?:@([\d.]+)(?:>([\d.]+))?)?(r?)", t)
    if not m:
        raise ValueError(f"bad segment '{txt}'. Use A-B, A-B@SPEED, A-B@FROM>TO (speed ramp), A-Br (reverse) or fA:SECONDS (freeze)")
    seg = {"a": float(m.group(1)), "b": float(m.group(2)), "speed": float(m.group(3) or 1), "rev": bool(m.group(5)), "freeze": 0.0}
    if m.group(4):
        seg["ramp_to"] = float(m.group(4))
    return seg


RAMP_STEPS = 12


def expand_ramp(s):
    """A segment with ramp_to becomes RAMP_STEPS slices whose speed eases (smoothstep) from `speed` to `ramp_to`.
    Slices are cut by output time so the ramp spans the whole clip smoothly. Reverse ramps run the slices backwards."""
    to = s.get("ramp_to")
    if not to or float(s.get("freeze") or 0) > 0:
        return [s]
    a, b, s0, s1 = float(s["a"]), float(s["b"]), float(s["speed"]), float(to)
    n = RAMP_STEPS
    cuts, pos = [], a
    for i in range(n):
        t = (i + 0.5) / n
        e = t * t * (3 - 2 * t)
        sp = s0 + (s1 - s0) * e
        w = (b - a) / n  # equal source slices: slow parts take longer on screen, as in a real ramp
        cuts.append({"a": pos, "b": pos + w, "speed": sp, "rev": False, "freeze": 0.0})
        pos += w
    if s.get("rev"):
        cuts = [dict(c, rev=True) for c in reversed(cuts)]
    return cuts


def validate(segs, dur=None):
    if not segs:
        raise ValueError("no segments: nothing to keep")
    out = []
    flat = []
    for s in segs:
        flat.extend(expand_ramp(s))
    for s in flat:
        a, b = float(s["a"]), float(s["b"])
        sp, fr = float(s.get("speed") or 1), float(s.get("freeze") or 0)
        if fr > 0:
            if not 0 <= a or (dur and a > dur):
                raise ValueError(f"freeze point {a} is outside the video")
            if fr > 30:
                raise ValueError("freeze longer than 30 s")
        else:
            if b - a < 0.04:
                raise ValueError(f"segment {a}-{b} is shorter than one frame")
            if a < 0 or (dur and b > dur + 0.05):
                raise ValueError(f"segment {a}-{b} is outside the video (length {dur})")
        if not SPEED_MIN <= sp <= SPEED_MAX:
            raise ValueError(f"speed {sp} must be between {SPEED_MIN} and {SPEED_MAX}")
        out.append({"a": a, "b": b, "speed": sp, "rev": bool(s.get("rev")), "freeze": fr})
    return out


def seg_len(s):
    return s["freeze"] if s["freeze"] > 0 else (s["b"] - s["a"]) / s["speed"]


def _atempo(sp):
    parts = []
    while sp > 2.0:
        parts.append(2.0); sp /= 2.0
    while sp < 0.5:
        parts.append(0.5); sp /= 0.5
    parts.append(sp)
    return ",".join(f"atempo={p:.5f}" for p in parts)


def duration(path):
    import subprocess
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None


def apply(src, out, segs, fps=None):
    """Write `out` from `src` following `segs`. Returns total duration in seconds."""
    dur = duration(src)
    segs = validate(segs, dur)
    aud = has_audio(src)
    v, a, labels = [], [], []
    for i, s in enumerate(segs):
        if s["freeze"] > 0:
            v.append(f"[0:v]trim=start={s['a']:.3f}:end={s['a'] + 0.3:.3f},setpts=PTS-STARTPTS,trim=end_frame=1,"
                     f"tpad=stop_mode=clone:stop_duration={s['freeze']:.3f},setpts=PTS-STARTPTS[v{i}]")
            if aud:
                a.append(f"aevalsrc=0:d={s['freeze']:.3f}:s=48000:c=stereo[a{i}]")
        else:
            rev = ",reverse" if s["rev"] else ""
            v.append(f"[0:v]trim=start={s['a']:.3f}:end={s['b']:.3f},setpts=PTS-STARTPTS{rev},setpts=PTS/{s['speed']:.5f}[v{i}]")
            if aud:
                ar = ",areverse" if s["rev"] else ""
                tp = "" if abs(s["speed"] - 1) < 1e-6 else "," + _atempo(s["speed"])
                a.append(f"[0:a]atrim=start={s['a']:.3f}:end={s['b']:.3f},asetpts=PTS-STARTPTS{ar}{tp},aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        labels.append(f"[v{i}]" + (f"[a{i}]" if aud else ""))
    n = len(segs)
    fc = ";".join(v + a) + ";" + "".join(labels) + f"concat=n={n}:v=1:a={1 if aud else 0}[vo]" + ("[ao]" if aud else "")
    cmd = [ffmpeg(), "-y", "-v", "error", "-i", str(src), "-filter_complex", fc, "-map", "[vo]"]
    if aud:
        cmd += ["-map", "[ao]", "-c:a", "aac", "-b:a", "192k"]
    total = sum(seg_len(x) for x in segs)
    cmd += ["-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run(cmd)
    return total
