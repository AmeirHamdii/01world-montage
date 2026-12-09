"""Render a timeline document (see timeline.py) to a video file with one ffmpeg call.

Video: tracks stack with V1 at the bottom, a black base fills gaps. Audio: audio tracks plus the sound of video clips, mixed, muted tracks skipped.
Clip speed changes picture and sound together. Nothing in the existing features calls this module."""
from __future__ import annotations
from pathlib import Path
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
    tracks = {t["id"]: t for t in doc["tracks"]}
    vorder = [t["id"] for t in doc["tracks"] if t["kind"] == "video"]
    clips = sorted(doc["clips"], key=lambda c: (vorder.index(c["track"]) if c["track"] in vorder else 99, c["start"]))
    for c in clips:
        m = doc["media"][c["media"]]
        t = tracks[c["track"]]
        i = len(inputs)
        inputs.append((m, c))
        if t["kind"] == "video":
            if m["kind"] == "image":
                vf.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps},"
                          f"trim=duration={T.clip_len(c):.6f},setpts=PTS-STARTPTS+{c['start']:.6f}/TB,format=yuva420p[v{i}]")
                vlabels.append((i, c))
            elif m["kind"] == "video":
                vf.append(f"[{i}:v]trim=start={c['in']:.6f}:end={c['out']:.6f},setpts=(PTS-STARTPTS)/{c['speed']:.6f}+{c['start']:.6f}/TB,"
                          f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps},format=yuva420p[v{i}]")
                vlabels.append((i, c))
        if m["kind"] in ("video", "audio") and not t["muted"] and has_audio(m["path"]):
            ms = int(round(c["start"] * 1000))
            lvl = (c.get("gain", 0.0) or 0.0) + (t.get("gain", 0.0) or 0.0)
            fi, fo = c.get("fade_in", 0.0) or 0.0, c.get("fade_out", 0.0) or 0.0
            ln = T.clip_len(c)
            af.append(f"[{i}:a]atrim=start={c['in']:.6f}:end={c['out']:.6f},asetpts=PTS-STARTPTS,{_atempo(c['speed'])},"
                      f"aformat=sample_rates=48000:channel_layouts=stereo,"
                      + (f"volume={lvl:.2f}dB," if abs(lvl) > 1e-9 else "")
                      + (f"afade=t=in:st=0:d={fi:.6f}," if fi > 1e-9 else "")
                      + (f"afade=t=out:st={max(0.0, ln - fo):.6f}:d={fo:.6f}," if fo > 1e-9 else "")
                      + f"adelay={ms}|{ms}[a{i}]")
            alabels.append(i)
    cmd = [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error"]
    for m, c in inputs:
        if m["kind"] == "image":
            cmd += ["-loop", "1", "-t", f"{T.clip_len(c):.6f}"]
        cmd += ["-i", str(m["path"])]
    chain = list(vf) + list(af)
    chain.append(f"color=c=black:s={w}x{h}:r={fps}:d={dur:.6f},format=yuva420p[base0]")
    prev = "base0"
    for n, (i, c) in enumerate(vlabels):
        chain.append(f"[{prev}][v{i}]overlay=eof_action=pass:enable='between(t,{c['start']:.6f},{T.clip_end(c):.6f})'[base{n + 1}]")
        prev = f"base{n + 1}"
    chain.append(f"[{prev}]format=yuv420p[vout]")
    if alabels:
        mix = "".join(f"[a{i}]" for i in alabels)
        chain.append(f"{mix}amix=inputs={len(alabels)}:normalize=0:duration=longest,apad,atrim=duration={dur:.6f}[aout]")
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
