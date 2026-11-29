"""Join several clips into one video: per-clip trim, transition between clips."""
from __future__ import annotations
import re
from pathlib import Path
from .common import ffmpeg, run
from .edl import duration, has_audio

XF = {"crossfade": "fade", "fade": "fade", "slide": "slideleft", "wipe": "wipeleft", "zoom": "circleopen",
      "glitch": "pixelize", "flash": "fadewhite", "whip": "slideleft", "dip": "fadeblack", "cut": None}
SIZES = {"vertical": (1080, 1920), "square": (1080, 1080), "wide": (1920, 1080)}


def parse_clip(spec):
    """'PATH[|A-B][|TRANSITION[:SEC]]' -> dict. TRANSITION is the one INTO this clip."""
    parts = str(spec).split("|")
    c = {"path": parts[0].strip(), "a": None, "b": None, "trans": None, "tdur": None}
    if not c["path"]:
        raise ValueError("empty clip path")
    for p in parts[1:]:
        p = p.strip()
        m = re.fullmatch(r"([\d.]+)-([\d.]+)", p)
        if m:
            c["a"], c["b"] = float(m.group(1)), float(m.group(2))
            if c["b"] <= c["a"]:
                raise ValueError(f"bad trim '{p}': end must be after start")
            continue
        m = re.fullmatch(r"([a-z]+)(?::([\d.]+))?", p)
        if not m or m.group(1) not in XF:
            raise ValueError(f"bad clip option '{p}'. Use A-B (seconds) or a transition: {', '.join(XF)}[:SEC]")
        c["trans"] = m.group(1)
        c["tdur"] = float(m.group(2)) if m.group(2) else None
    return c


def join(clips, out, trans="crossfade", tdur=0.4, size="vertical", fps=30, fit="cover"):
    if fit not in ("cover", "contain"):
        raise ValueError("fit must be cover (fill and crop) or contain (black bars)")
    if not clips:
        raise ValueError("give at least one --clip")
    if trans not in XF:
        raise ValueError(f"unknown transition '{trans}'. Choose from: {', '.join(XF)}")
    if size not in SIZES:
        raise ValueError(f"unknown size '{size}'. Choose from: {', '.join(SIZES)}")
    W, H = SIZES[size]
    cs = [c if isinstance(c, dict) else parse_clip(c) for c in clips]
    for c in cs:
        if not Path(c["path"]).exists():
            raise FileNotFoundError(c["path"])
        d = duration(c["path"])
        if d is None:
            raise ValueError(f"cannot read {c['path']}")
        c["a"] = 0.0 if c["a"] is None else c["a"]
        c["b"] = d if c["b"] is None else min(c["b"], d)
        if c["b"] - c["a"] < 0.2:
            raise ValueError(f"clip {c['path']} is too short after trim")
        c["len"] = c["b"] - c["a"]
    aud = any(has_audio(c["path"]) for c in cs)
    cmd = [ffmpeg(), "-y", "-v", "error"]
    for c in cs:
        cmd += ["-i", c["path"]]
    f = []
    for i, c in enumerate(cs):
        f.append(f"[{i}:v]trim=start={c['a']:.3f}:end={c['b']:.3f},setpts=PTS-STARTPTS,fps={fps},"
                 + (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p[v{i}]" if fit == "cover" else
                 f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p[v{i}]"))
        if aud:
            if has_audio(c["path"]):
                f.append(f"[{i}:a]atrim=start={c['a']:.3f}:end={c['b']:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo[a{i}]")
            else:
                f.append(f"aevalsrc=0:d={c['len']:.3f}:s=48000:c=stereo[a{i}]")
    cur_v, cur_a, total = "v0", "a0", cs[0]["len"]
    for i in range(1, len(cs)):
        c = cs[i]
        kind = c["trans"] or trans
        d = c["tdur"] if c["tdur"] is not None else tdur
        d = max(0.05, min(d, cs[i - 1]["len"] * 0.5, c["len"] * 0.5)) if XF[kind] else 0.05
        name = XF[kind] or "fade"
        f.append(f"[{cur_v}][v{i}]xfade=transition={name}:duration={d:.3f}:offset={total - d:.3f}[x{i}]")
        cur_v = f"x{i}"
        if aud:
            f.append(f"[{cur_a}][a{i}]acrossfade=d={d:.3f}[y{i}]")
            cur_a = f"y{i}"
        total += c["len"] - d
    cmd += ["-filter_complex", ";".join(f), "-map", f"[{cur_v}]"]
    if aud:
        cmd += ["-map", f"[{cur_a}]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run(cmd)
    return total
