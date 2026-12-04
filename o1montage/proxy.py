"""Proxy media for smooth editing of long or heavy files (M1). Optional: nothing calls this unless an editor asks for it.

A proxy is a small all-keyframe-friendly H.264 copy (default 540 px on the short side, every frame a safe seek point every 0.5 s)
stored in a cache folder named from the source path, size and modification time, so a changed file never reuses a stale proxy.
Proxies keep the same duration and frame rate, so a timeline can switch between original and proxy without moving any cut."""
from __future__ import annotations
import hashlib, os, re, subprocess
from pathlib import Path
from .common import ffmpeg, CACHE

SHORT_SIDE = 540


def proxy_dir() -> Path:
    d = Path(os.environ.get("O1M_PROXY", CACHE / "proxy"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def key(src) -> str:
    p = Path(src)
    st = p.stat()
    return hashlib.sha1(f"{p.resolve()}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:16]


def proxy_path(src, short=SHORT_SIDE) -> Path:
    return proxy_dir() / f"{key(src)}-{short}.mp4"


def command(src, out, short=SHORT_SIDE, fps=None):
    vf = f"scale='if(gt(iw,ih),-2,{short})':'if(gt(iw,ih),{short},-2)',setsar=1" + (f",fps={fps}" if fps else "")
    return [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vf", vf,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-g", "15", "-keyint_min", "15", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-movflags", "+faststart", str(out)]


def make(src, short=SHORT_SIDE, fps=None, force=False) -> Path:
    """Return the proxy for src, creating it if missing. The file appears only when complete (written to .part then renamed)."""
    src = Path(src)
    if not src.is_file():
        raise FileNotFoundError(src)
    out = proxy_path(src, short)
    if out.is_file() and not force:
        return out
    part = out.with_suffix(".part.mp4")
    r = subprocess.run(command(src, part, short, fps), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0 or not part.is_file():
        part.unlink(missing_ok=True)
        raise RuntimeError("proxy failed: " + r.stderr.decode("utf-8", "replace")[-600:])
    os.replace(part, out)
    return out


def swap(doc: dict, use_proxy: bool, short=SHORT_SIDE) -> dict:
    """Copy of a timeline document with each video media path pointing at its proxy (or back to the original).
    The original path is kept in media['orig'] so switching back is exact. Missing proxies are left on the original."""
    import copy
    d = copy.deepcopy(doc)
    for m in d["media"].values():
        if m["kind"] != "video":
            continue
        orig = m.get("orig", m["path"])
        if use_proxy:
            pp = proxy_path(orig, short) if Path(orig).is_file() else None
            if pp and pp.is_file():
                m["orig"], m["path"] = orig, str(pp)
        else:
            m["path"] = orig
            m.pop("orig", None)
    return d
