"""Shared helpers: paths, brand kit, ffmpeg discovery, small utilities."""
from __future__ import annotations
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
CACHE = Path(os.environ.get("O1M_CACHE", Path.home() / ".cache" / "01world-montage"))
CACHE.mkdir(parents=True, exist_ok=True)

DEFAULT_BRAND = {
    "name": "01 World",
    "handle": "@01worldagency",
    "ink": "#071C22",
    "petrol": "#0B4F5C",
    "sand": "#E3CFA8",
    "coral": "#FF6B5B",
    "mint": "#7FE3C4",
    "white": "#FFFFFF",
    "yellow": "#FFD43B",
    "font_display": "NotoKufiArabic-Black.ttf",
    "font_body": "NotoKufiArabic-Bold.ttf",
    "font_soft": "NotoKufiArabic-Medium.ttf",
}


def hex2rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_brand(path: str | None = None) -> dict:
    b = dict(DEFAULT_BRAND)
    p = Path(path) if path else ROOT / "brand.yaml"
    if p.exists():
        try:
            import yaml
            b.update(yaml.safe_load(p.read_text(encoding="utf-8")) or {})
        except Exception as e:  # pragma: no cover
            log(f"brand file ignored: {e}")
    return b


def log(*a):
    print("[01m]", *a, file=sys.stderr, flush=True)


_FF = None


def ffmpeg() -> str:
    global _FF
    if _FF:
        return _FF
    env = os.environ.get("O1M_FFMPEG")
    if env and Path(env).exists():
        _FF = env
    else:
        # a packaged build carries its own ffmpeg next to the executable; use that before anything else
        here = Path(sys.executable).parent if getattr(sys, "frozen", False) else None
        for cand in ([here / "ffmpeg.exe", here / "ffmpeg", here / "_internal" / "ffmpeg.exe", here / "_internal" / "ffmpeg"]
                     if here else []):
            if cand.is_file():
                _FF = str(cand)
                return _FF
        _FF = _FF or shutil.which("ffmpeg")
        if not _FF:
            try:
                import imageio_ffmpeg
                _FF = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                raise RuntimeError("ffmpeg not found. Run the installer (install.sh / install.ps1).")
    return _FF


def run(cmd, check=True, capture=True):
    r = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None,
                       stderr=subprocess.PIPE if capture else None)
    if check and r.returncode != 0:
        err = (r.stderr or b"").decode("utf-8", "replace")[-1500:]
        raise RuntimeError(f"command failed ({r.returncode}): {' '.join(map(str, cmd))[:200]}\n{err}")
    return r


def has_audio(path) -> bool:
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return b"Audio:" in r.stderr


def video_size(path):
    """(width, height) of the first video stream, read from ffmpeg's banner (no ffprobe needed)."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for line in r.stderr.decode("utf-8", "replace").splitlines():
        if "Video:" in line:
            m = re.search(r"[, ](\d{2,5})x(\d{2,5})[, \[]", line)
            if m:
                return int(m[1]), int(m[2])
    raise ValueError(f"could not read video size of {path}")


def media_duration(path) -> float:
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(rb"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        return 0.0
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def slug(s: str, n=40) -> str:
    s = re.sub(r"[^\w\-]+", "-", s, flags=re.UNICODE).strip("-")
    return s[:n] or "x"


def ease_out_back(x: float, k=1.70158) -> float:
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + (k + 1) * x ** 3 + k * x ** 2


def ease_out_cubic(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_in_out(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Progress:
    def __init__(self, cb=None):
        self.cb = cb
        self.t0 = time.time()

    def __call__(self, stage: str, frac: float = 0.0):
        if self.cb:
            self.cb(stage, frac)
        else:
            pct = int(frac * 100)
            if not frac or pct // 20 != getattr(self, "_last", -1):
                self._last = pct // 20
                log(f"{stage} {pct}%" if frac else stage)
