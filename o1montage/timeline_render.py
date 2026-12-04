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
            af.append(f"[{i}:a]atrim=start={c['in']:.6f}:end={c['out']:.6f},asetpts=PTS-STARTPTS,{_atempo(c['speed'])},"
                      f"aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms}[a{i}]")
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
