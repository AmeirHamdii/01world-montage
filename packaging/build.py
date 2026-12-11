"""Build the editor into a folder that runs with no terminal and no Python on the machine.

One command on any platform: `python packaging/build.py`. ffmpeg comes inside through imageio-ffmpeg, so nothing is
assumed about what the machine has. Heavy packages the editor never imports are left out, and a short prune pass
drops what PyInstaller copies but nothing uses.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEP = ";" if sys.platform.startswith("win") else ":"

# imported nowhere in the editor, or optional with a working fallback
EXCLUDE = ["ctranslate2", "sentencepiece", "av", "playwright", "torch", "mediapipe", "matplotlib",
           "onnxruntime", "tokenizers", "hf_xet", "aiohttp", "huggingface_hub", "tkinter", "IPython"]


def check_opencv() -> str:
    """The GUI OpenCV pulls Qt and X11 and cannot be pruned: it is linked into the binary. Only the headless one is
    a declared dependency, so a stray GUI install is caught here instead of silently adding ~130 MB to the bundle."""
    import importlib.metadata as md
    have = {d.metadata["Name"].lower() for d in md.distributions() if d.metadata["Name"]}
    if "opencv-contrib-python" in have or "opencv-python" in have:
        raise SystemExit(
            "opencv-python / opencv-contrib-python is installed and pulls Qt and X11 into the build (about 130 MB).\n"
            "Uninstall it and keep only opencv-python-headless:\n"
            "  pip uninstall -y opencv-contrib-python opencv-python && pip install opencv-python-headless")
    return "opencv-python-headless"


def bundle_ffmpeg(folder: Path, path: str) -> Path:
    """Put the given ffmpeg next to the app and drop the 165 MB copy imageio-ffmpeg ships, so only one is inside."""
    src = Path(path)
    if not src.is_file():
        raise SystemExit(f"no ffmpeg at {src}")
    dest = folder / ("ffmpeg.exe" if sys.platform.startswith("win") else "ffmpeg")
    shutil.copy2(src, dest)
    dest.chmod(0o755)
    for d in folder.rglob("imageio_ffmpeg"):
        b = d / "binaries"
        if b.is_dir():
            shutil.rmtree(b, ignore_errors=True)
    return dest


def build() -> Path:
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--name", "01world-montage",
           "--onedir", "--console", "--collect-all", "imageio_ffmpeg", "--collect-submodules", "o1montage",
           "--hidden-import", "o1montage.webui"]
    for m in EXCLUDE:
        cmd += ["--exclude-module", m]
    cmd += ["--add-data", f"o1montage/timeline.html{SEP}o1montage",
            "--add-data", f"fonts{SEP}fonts",
            "--add-data", f"brand.yaml{SEP}.",
            "packaging/entry.py"]
    subprocess.run(cmd, cwd=str(ROOT), check=True)
    return ROOT / "dist" / "01world-montage"


def prune(folder: Path) -> list[str]:
    """Delete what PyInstaller copies and nothing uses. Everything removed is listed, so the step is auditable."""
    removed = []
    for pattern in ("**/__pycache__", "**/*.pyc", "**/tests", "**/test", "**/cv2/qt", "**/cv2/data",
                    "**/*.dist-info", "**/*.egg-info", "**/include", "**/share/doc"):
        for p in folder.glob(pattern):
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.exists():
                p.unlink(missing_ok=True)
            removed.append(str(p.relative_to(folder)))
    return removed


def size_mb(folder: Path) -> float:
    """Real disk usage, the number a person sees in their file manager: hardlinked files count once."""
    total, seen = 0, set()
    for f in folder.rglob("*"):
        try:
            st = f.stat()
        except OSError:
            continue
        key = (st.st_dev, st.st_ino)
        if key in seen:
            continue
        seen.add(key)
        total += st.st_blocks * 512
    return round(total / 1e6, 1)


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", help="bundle this ffmpeg binary instead of the one imageio-ffmpeg ships")
    args = ap.parse_args()
    check_opencv()
    folder = build()
    before = size_mb(folder)
    removed = prune(folder)
    if args.ffmpeg:
        kept = bundle_ffmpeg(folder, args.ffmpeg)
        print(f"bundled ffmpeg: {kept} ({kept.stat().st_size / 1e6:.0f} MB)")
    after = size_mb(folder)
    exe = folder / ("01world-montage.exe" if sys.platform.startswith("win") else "01world-montage")
    print(f"bundle: {after} MB after pruning (was {before} MB, {len(removed)} paths removed)")
    print(f"runs from: {exe}")
    return 0 if exe.is_file() else 1


if __name__ == "__main__":
    raise SystemExit(main())
