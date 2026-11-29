"""Before/after wipe: two videos (or stills) of the same shot, revealed left to right with a thin line."""
from __future__ import annotations
import subprocess
from pathlib import Path
from .common import ffmpeg


def _dims(p):
    r = subprocess.run([ffmpeg().replace("ffmpeg", "ffprobe") if "ffmpeg" in ffmpeg() else "ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)


def before_after(before, after, out, hold=0.8, wipe=1.6, tail=1.0, line=True, fps=24):
    """hold seconds of 'before', a wipe of `wipe` seconds, `tail` seconds of 'after'. Inputs loop if shorter."""
    for p in (before, after):
        if not Path(p).exists():
            raise FileNotFoundError(p)
    if min(hold, wipe, tail) < 0 or wipe <= 0:
        raise ValueError("hold/tail must be >= 0 and wipe > 0")
    w, h = _dims(before)
    total = hold + wipe + tail
    p = f"clip((T-{hold})/{wipe},0,1)"
    ln = f"if(lt(abs(X-W*{p}),3)*gt({p},0)*lt({p},1),255,B)" if line else "B"
    expr = f"if(lt(X,W*{p}),{ln.replace('B', 'B')},A)" if False else f"if(lt(X,W*{p}),{ln},A)"
    # blend: A = first input (before), B = second input (after)
    fc = (f"[0:v]scale={w}:{h},fps={fps},format=gbrp,setsar=1[a];[1:v]scale={w}:{h},fps={fps},format=gbrp,setsar=1[b];"
          f"[a][b]blend=all_expr='{expr}',format=yuv420p[v]")
    cmd = [ffmpeg(), "-y", "-v", "error", "-stream_loop", "-1", "-i", str(before), "-stream_loop", "-1", "-i", str(after),
           "-filter_complex", fc, "-map", "[v]", "-t", f"{total}", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
           "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return {"out": str(out), "seconds": total, "size": f"{w}x{h}"}
