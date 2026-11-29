"""Realistic human characters: Blender 4.2 (free, portable) + MPFB2 (MakeHuman for Blender) + CC0 asset packs,
driven by the free Quaternius animation library. Everything is downloaded once, on first use, into ~/.o1montage."""
from __future__ import annotations
import json, shutil, subprocess, tempfile, time, urllib.request, zipfile
from pathlib import Path
from .common import ffmpeg, run
from .blender import SCENES, ensure_character

HOME = Path.home() / ".o1montage"
B42_URL = "https://download.blender.org/release/Blender4.2/blender-4.2.23-linux-x64.tar.xz"
MPFB_URL = "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip"
PACKS = {  # name: (url, licence)
    "makehuman_system_assets": ("https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip", "CC0"),
    "shirts01": ("https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip", "CC0"),
    "pants01": ("https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip", "CC0"),
    "suits01": ("https://files.makehumancommunity.org/asset_packs/suits01/suits01_cc0.zip", "CC0"),
}
LICENSES = {
    "Blender 4.2": "GPL (we only run it; renders are ours)",
    "MPFB2 2.0.18": "GPL-3.0 code, run as a tool; CC0 for its base mesh and system assets",
    "MakeHuman asset packs listed in PACKS": "CC0",
    "Quaternius Universal Animation Library": "CC0",
}
PRESETS = {"draft": dict(samples=10, scale=0.33), "standard": dict(samples=48, scale=0.67), "final": dict(samples=160, scale=1.0)}
SIZES = {"vertical": (1080, 1920), "square": (1080, 1080), "wide": (1920, 1080)}
SKINS = ["young_caucasian_male", "middleage_caucasian_male", "old_caucasian_male", "young_african_male", "middleage_african_male", "young_asian_male",
         "middleage_asian_male", "young_caucasian_female", "middleage_caucasian_female", "young_african_female", "young_asian_female", "middleage_asian_female"]


def _download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (01world-montage asset installer)"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)


def blender42() -> Path:
    return HOME / "blender42" / "blender-4.2.23-linux-x64" / "blender"


def _data_dir(b: Path) -> Path:
    s = Path(tempfile.mkdtemp()) / "loc.py"
    s.write_text('import bpy\nbpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")\n'
                 'from bl_ext.user_default.mpfb.services import LocationService\nprint("DATADIR", LocationService.get_user_data())\n')
    r = subprocess.run([str(b), "-b", "--factory-startup", "-P", str(s)], capture_output=True, text=True)
    for ln in r.stdout.splitlines():
        if ln.startswith("DATADIR "):
            return Path(ln.split(" ", 1)[1].strip())
    raise RuntimeError("MPFB did not start:\n" + r.stdout[-600:])


def ensure_human_stack(log=print) -> Path:
    """Download and set up Blender 4.2 + MPFB2 + CC0 packs (about 700 MB, once). Returns the Blender 4.2 binary."""
    b = blender42()
    if not b.exists():
        log("downloading Blender 4.2 (free) ...")
        d = HOME / "blender42"
        d.mkdir(parents=True, exist_ok=True)
        t = d / "b.tar.xz"
        _download(B42_URL, t)
        subprocess.run(["tar", "xf", str(t), "-C", str(d)], check=True)
        t.unlink()
    ok = HOME / "mpfb" / "installed.flag"
    if not ok.exists():
        (HOME / "mpfb" / "packs").mkdir(parents=True, exist_ok=True)
        z = HOME / "mpfb" / "mpfb.zip"
        if not z.exists():
            log("downloading MPFB2 (MakeHuman for Blender) ...")
            _download(MPFB_URL, z)
        r = subprocess.run([str(b), "-b", "--factory-startup", "--command", "extension", "install-file", "-r", "user_default", "--enable", str(z)],
                           capture_output=True, text=True)
        data = _data_dir(b)
        data.mkdir(parents=True, exist_ok=True)
        for name, (url, lic) in PACKS.items():
            pz = HOME / "mpfb" / "packs" / f"{name}.zip"
            if not pz.exists():
                log(f"downloading asset pack {name} ({lic}) ...")
                _download(url, pz)
            zipfile.ZipFile(pz).extractall(data)
        ok.write_text("ok")
    return b


def list_assets() -> dict:
    """Names of installed hair / clothes / skins / eyebrows (after ensure_human_stack)."""
    b = blender42()
    data = _data_dir(b)
    out = {}
    for k in ("hair", "clothes", "skins", "eyebrows"):
        d = data / k
        out[k] = sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []
    return out


def human(out, seconds=3.0, preset="draft", size="vertical", anim="Walk_Loop", gender="male", skin=None, hair=None, clothes=None, eyebrows="eyebrow003",
          age=0.5, muscle=0.5, weight=0.5, height=0.5, shot="full", skin_tone=None, lens=50.0, samples=None, root_motion=False, bg="#2A3038", ground="#3A424D", keep=False):
    """One realistic clothed human playing one Quaternius animation, rendered with Cycles."""
    if gender not in ("male", "female"):
        raise ValueError("gender: male or female")
    if preset not in PRESETS or size not in SIZES or shot not in ("full", "face", "medium"):
        raise ValueError("bad preset, size or shot (shot: full, face or medium)")
    skin = skin or f"middleage_caucasian_{gender}"
    if clothes is None:
        clothes = ["male_casualsuit01", "shoes01"] if gender == "male" else ["female_casualsuit01", "shoes02"]
    elif isinstance(clothes, str):
        clothes = [c.strip() for c in clothes.split(",") if c.strip()]
    hair = hair if hair is not None else ("short02" if gender == "male" else "long01")
    b = ensure_human_stack()
    have = list_assets()
    for kind, vals in (("skins", [skin]), ("hair", [hair] if hair else []), ("clothes", clothes), ("eyebrows", [eyebrows])):
        for v in vals:
            if v not in have[kind]:
                raise ValueError(f"unknown {kind[:-1] if kind != 'clothes' else 'clothes'} '{v}'. Installed: {', '.join(have[kind])}")
    ensure_character()
    fbx = HOME / "assets" / "Animation Library[Standard]" / "Unreal Engine" / "AL_Standard.fbx"
    pr = PRESETS[preset]
    W0, H0 = SIZES[size]
    W, H = int(W0 * pr["scale"]) // 2 * 2, int(H0 * pr["scale"]) // 2 * 2
    fps = 24
    n = int(round(seconds * fps))
    tmp = Path(tempfile.mkdtemp(prefix="o1human_"))
    params = dict(anim_fbx=str(fbx), anim=anim, fps=fps, samples=samples or pr["samples"], width=W, height=H, skin=skin, hair=hair, clothes=clothes,
                  eyebrows=eyebrows, gender=1.0 if gender == "male" else 0.0, age=age, muscle=muscle, weight=weight, shot=shot, skin_tone=skin_tone,
                  lens=lens, root_motion=root_motion, bg=bg, ground=ground, out_dir=str(tmp / "frames"), frames=list(range(n)))
    params["height_macro"] = height
    (tmp / "p.json").write_text(json.dumps(params))
    t0 = time.time()
    r = subprocess.run([str(b), "-b", "--factory-startup", "-P", str(SCENES / "human.py"), "--", str(tmp / "p.json")],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if "O1_ERR" in r.stdout:
        raise ValueError(next(l for l in r.stdout.splitlines() if "O1_ERR" in l).replace("O1_ERR ", ""))
    nf = len(list((tmp / "frames").glob("f_*.png")))
    if "O1_BLENDER_DONE" not in r.stdout or nf < 1:
        raise RuntimeError("Blender render failed:\n" + "\n".join(r.stdout.splitlines()[-15:]))
    secs = time.time() - t0
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg(), "-y", "-v", "error", "-framerate", str(fps), "-i", str(tmp / "frames" / "f_%04d.png"), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])
    if not keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"out": str(out), "frames": nf, "render_seconds": round(secs, 1), "sec_per_frame": round(secs / max(nf, 1), 2), "size": f"{W}x{H}", "fps": fps, "anim": anim,
            "samples": params["samples"]}
