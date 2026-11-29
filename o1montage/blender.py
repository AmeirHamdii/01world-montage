"""Blender module: headless runner + parameterised scene templates. Free tools only (Blender is GPL, used as an external program).

Text is shaped by our own Arabic engine (HarfBuzz) and handed to Blender as a mask, so Arabic is never mangled by Blender."""
from __future__ import annotations
import json, os, shutil, subprocess, tempfile, time
from pathlib import Path
from .common import ffmpeg, run
from .textfx import render_word

SCENES = Path(__file__).parent / "blender_scenes"
TEMPLATES = {"title3d": "3D title with camera move (orbit, push, rise, swing)"}
OUTFITS = ["casual", "suit", "hoodie", "sport"]
MOVES = ["orbit", "push", "rise", "swing", "still"]
PRESETS = {  # width, height, fps, engine, samples, slices   (1 core / 2 GB machine)
    "draft": dict(scale=0.33, fps=15, samples=4, slices=10),
    "standard": dict(scale=0.67, fps=24, samples=12, slices=18),
    "final": dict(scale=1.0, fps=30, samples=24, slices=28),
}
SIZES = {"vertical": (1080, 1920), "square": (1080, 1080), "wide": (1920, 1080)}


def cutout(path):
    """RGBA of a product photo. Uses its own transparency; else a free GrabCut cut-out from the border."""
    import cv2, numpy as np
    im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(path)
    if im.ndim == 3 and im.shape[2] == 4 and (im[..., 3] < 250).mean() > 0.02:
        rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    else:
        bgr = im[..., :3] if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
        h, w = bgr.shape[:2]
        k = 1000 / max(h, w)
        if k < 1:
            bgr = cv2.resize(bgr, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
            h, w = bgr.shape[:2]
        mask = np.zeros((h, w), np.uint8)
        rect = (int(w * 0.04), int(h * 0.04), int(w * 0.92), int(h * 0.92))
        bg_, fg_ = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(bgr, mask, rect, bg_, fg_, 4, cv2.GC_INIT_WITH_RECT)
        a = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
        a = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), (0, 0), 1.5)
        rgba = np.dstack([cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), a])
    ys, xs = np.where(rgba[..., 3] > 8)
    if len(ys) == 0:
        raise ValueError("could not find the product in the image; use a PNG with transparent background")
    pad = 8
    return rgba[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]


def find_blender():
    cands = [os.environ.get("O1_BLENDER"), shutil.which("blender")]
    home = Path.home()
    for pat in ("blender/*/blender", "blender*/blender", "Blender*/blender"):
        cands += [str(p) for p in sorted(home.glob(pat))]
    cands += [str(p) for p in sorted(Path("/downloads").glob("**/blender-*/blender"))[:2]]
    for c in cands:
        if c and Path(c).exists() and os.access(c, os.X_OK):
            return c
    raise FileNotFoundError("Blender not found. Download the portable Blender 3.6+ from https://download.blender.org/release/ , unpack it, then set O1_BLENDER=/path/to/blender (or put it in ~/blender/)")


def title3d(text, out, move="orbit", seconds=3.0, preset="draft", size="vertical", engine="eevee",
            front="#F7F2E7", side="#FF8A70", bg="#1B6272", bg2="#071F26", depth=1.3, font="NotoKufiArabic-Black.ttf",
            transparent=False, keep=False, lens=50.0, image=None, reflect=True):
    if move not in MOVES:
        raise ValueError(f"unknown camera move '{move}'. Choose from: {', '.join(MOVES)}")
    if preset not in PRESETS:
        raise ValueError(f"unknown preset '{preset}'. Choose from: {', '.join(PRESETS)}")
    if size not in SIZES:
        raise ValueError(f"unknown size '{size}'. Choose from: {', '.join(SIZES)}")
    if engine not in ("eevee", "cycles"):
        raise ValueError("engine must be eevee or cycles")
    if not str(text).strip() and not image:
        raise ValueError("title text is empty")
    if not 0.1 <= seconds <= 20:
        raise ValueError("seconds must be between 0.1 and 20")
    pr = PRESETS[preset]
    W0, H0 = SIZES[size]
    W, H = int(W0 * pr["scale"]) // 2 * 2, int(H0 * pr["scale"]) // 2 * 2
    blender = find_blender()
    tmp = Path(tempfile.mkdtemp(prefix="o1blender_"))
    lines = []
    for i, ln in enumerate(str(text or "").split("|")):
        ln = ln.strip()
        if not ln:
            continue
        im = render_word(ln, font, 220, fill=(255, 255, 255), pad=24)
        from PIL import Image
        p = tmp / f"line{i}.png"
        Image.fromarray(im).save(p)
        lines.append({"png": str(p), "w": im.shape[1], "h": im.shape[0], "scale": 1.0})
    # text widest line = 6 world units (0.9 of it when a product image is shown)
    if lines:
        wmax = max(l["w"] for l in lines)
        for l in lines:
            l["scale"] = l["w"] / wmax * (0.9 if image else 1.0)
    unit, sensor = 6.0, 36.0
    if image:
        from PIL import Image as _I
        im = cutout(image)
        pp = tmp / "product.png"
        _I.fromarray(im).save(pp)
        lines.append({"png": str(pp), "w": im.shape[1], "h": im.shape[0], "scale": 0.8, "textured": True})
    vis_per_d = sensor / lens * (W / max(W, H))
    stack_h = sum(l["scale"] * unit * l["h"] / l["w"] for l in lines) + 0.25 * (len(lines) - 1)
    stack_w = max(l["scale"] for l in lines) * unit
    vis_h_per_d = sensor / lens * (H / max(W, H))
    D = max(stack_w / (0.93 * vis_per_d), stack_h * (1.25 if image else 1.0) / (0.80 * vis_h_per_d))
    params = dict(width=W, height=H, fps=pr["fps"], frames=int(round(seconds * pr["fps"])), out_dir=str(tmp / "frames"),
                  engine=engine, samples=pr["samples"], slices=pr["slices"], transparent=bool(transparent), lines=lines,
                  front=front, side=side, bg=bg, bg2=bg2, depth=(min(depth, 0.3) if image else depth), reflect=reflect, lens=lens, distance=D, move=move)
    (tmp / "frames").mkdir()
    (tmp / "p.json").write_text(json.dumps(params))
    cmd = [blender, "-b", "-noaudio", "-P", str(SCENES / "title3d.py"), "--", str(tmp / "p.json")]
    if shutil.which("xvfb-run") and engine == "eevee":
        cmd = ["xvfb-run", "-a"] + cmd
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    n = len(list((tmp / "frames").glob("f_*.png")))
    if "O1_BLENDER_DONE" not in r.stdout or n < params["frames"]:
        raise RuntimeError("Blender render failed:\n" + "\n".join(r.stdout.splitlines()[-15:]))
    secs = time.time() - t0
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    if transparent:
        shutil.copytree(tmp / "frames", str(out) + "_frames", dirs_exist_ok=True)
    run([ffmpeg(), "-y", "-v", "error", "-framerate", str(pr["fps"]), "-i", str(tmp / "frames" / "f_%04d.png"),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])
    if not keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"out": str(out), "frames": n, "render_seconds": round(secs, 1), "sec_per_frame": round(secs / max(n, 1), 2),
            "size": f"{W}x{H}", "fps": pr["fps"], "engine": engine, "preset": preset}


CHAR_URL = "https://opengameart.org/sites/default/files/universal_animation_librarystandard.zip"
CHAR_REL = "Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb"
THEMES = {
    "night": dict(horizon="#3B2A63", zenith="#07081A", ground="#1B2236", stage="#22304A", moon="#FFD9B0", mountain="#141A33", rock="#2A3350",
                  accent="#FF8A70", title="#F7F2E7", title_side="#FF8A70", character="#CFE9E4"),
    "desert": dict(horizon="#FF9A62", zenith="#2B2F6B", ground="#B5683F", stage="#6B3B2A", moon="#FFE6B8", mountain="#5A2F4A", rock="#7A4631",
                   accent="#8FD6C4", title="#FFF4E0", title_side="#0E3A43", character="#F7F2E7"),
}


def ensure_character():
    """Free CC0 rigged mannequin + 46 animations (Quaternius Universal Animation Library). Public download, cached."""
    d = Path.home() / ".o1montage" / "assets"
    glb = d / CHAR_REL
    if glb.exists():
        return str(glb)
    import urllib.request, zipfile
    d.mkdir(parents=True, exist_ok=True)
    z = d / "ual.zip"
    urllib.request.urlretrieve(CHAR_URL, z)
    zipfile.ZipFile(z).extractall(d)
    if not glb.exists():
        raise FileNotFoundError("character model not found after download")
    return str(glb)


def world(text, out, seconds=4.0, preset="draft", size="vertical", theme="night", product="bottle", character=True,
          anim="Idle_Talking_Loop", model=None, keep=False, title_width=None, lens=35.0, product_model=None):
    """Imaginary night world: sky, moon, stars, dunes, rocks, mountains, a rigged character, a full-3D product, the title in the scene."""
    if theme not in THEMES:
        raise ValueError(f"unknown theme '{theme}'. Choose from: {', '.join(THEMES)}")
    if product not in (None, "none", "bottle", "can", "jar"):
        raise ValueError("product must be bottle, can, jar or none")
    if preset not in PRESETS or size not in SIZES:
        raise ValueError("bad preset or size")
    pr = PRESETS[preset]
    W0, H0 = SIZES[size]
    W, H = int(W0 * pr["scale"]) // 2 * 2, int(H0 * pr["scale"]) // 2 * 2
    blender = find_blender()
    if product_model:
        if not Path(product_model).exists():
            raise FileNotFoundError(product_model)
        if Path(product_model).suffix.lower() not in (".glb", ".gltf", ".obj"):
            raise ValueError("product model must be .glb, .gltf or .obj")
        product = None
    if character and not model:
        model = ensure_character()
    tmp = Path(tempfile.mkdtemp(prefix="o1world_"))
    from PIL import Image
    lines = []
    for i, ln in enumerate(str(text or "").split("|")):
        ln = ln.strip()
        if not ln:
            continue
        im = render_word(ln, "NotoKufiArabic-Black.ttf", 220, fill=(255, 255, 255), pad=24)
        p = tmp / f"line{i}.png"
        Image.fromarray(im).save(p)
        lines.append({"png": str(p), "w": im.shape[1], "h": im.shape[0]})
    if lines:
        wm = max(l["w"] for l in lines)
        for l in lines:
            l["scale"] = l["w"] / wm
    n = int(round(seconds * pr["fps"]))
    wide = W > H
    title_width = title_width or (4.4 if not wide else 7.0)
    params = dict(width=W, height=H, fps=pr["fps"], frames=n, out_dir=str(tmp / "frames"), samples=pr["samples"], slices=pr["slices"],
                  theme=THEMES[theme], lines=lines, title_width=title_width, title_z=4.1, title_y=7.5, title_depth=0.6,
                  product=None if product in (None, "none") else product, product_x=1.4, product_model=str(product_model) if product_model else None, product_height=1.7,
                  model=model if character else None, anim=anim, action_fps=30, char_x=-1.4, char_turn=-15, lens=lens,
                  cam_start=-8.0 if not wide else -9, cam_end=-3.0 if not wide else -3.5, cam_x0=-2.2, cam_x1=0.9, cam_z0=1.2, cam_z1=2.0, look_z0=1.7, look_z1=1.9)
    (tmp / "frames").mkdir()
    (tmp / "p.json").write_text(json.dumps(params))
    cmd = [blender, "-b", "-noaudio", "-P", str(SCENES / "world.py"), "--", str(tmp / "p.json")]
    if shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a"] + cmd
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    nf = len(list((tmp / "frames").glob("f_*.png")))
    if "O1_BLENDER_DONE" not in r.stdout or nf < n:
        raise RuntimeError("Blender render failed:\n" + "\n".join(r.stdout.splitlines()[-15:]))
    secs = time.time() - t0
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run([ffmpeg(), "-y", "-v", "error", "-framerate", str(pr["fps"]), "-i", str(tmp / "frames" / "f_%04d.png"),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])
    if not keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"out": str(out), "frames": nf, "render_seconds": round(secs, 1), "sec_per_frame": round(secs / max(nf, 1), 2), "size": f"{W}x{H}", "fps": pr["fps"], "preset": preset}


HDRI_URL = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/studio_small_09_1k.hdr"


def ensure_hdri():
    """Poly Haven studio HDRI (CC0), public download, cached."""
    d = Path.home() / ".o1montage" / "assets"
    d.mkdir(parents=True, exist_ok=True)
    f = d / "studio_small_09_1k.hdr"
    if not f.exists():
        import urllib.request
        urllib.request.urlretrieve(HDRI_URL, f)
    return str(f)


def character(out, seconds=3.0, preset="draft", size="vertical", anim="Idle_Talking_Loop", model=None, hdri=True,
              body=None, move="orbit", base=None, hair=None, hair_color=None, style=None, screen_image=None, outfit=None, outfit_colors=None, env=None, sign=None, lighting=None, shot=None, fg_prop=None, grade=None, ground="#0E3A43", bg="#1B6272", keep=False, transparent=False, lens=55.0):
    """One rigged character playing one animation, studio HDRI light, auto-framed camera move."""
    if move not in MOVES:
        raise ValueError(f"unknown camera move '{move}'. Choose from: {', '.join(MOVES)}")
    if preset not in PRESETS or size not in SIZES:
        raise ValueError("bad preset or size")
    if style not in (None, "clay", "final") or lighting not in (None, "duo", "studio") or shot not in (None, "closeup", "full") or grade not in (None, "cine"):
        raise ValueError("style: clay|final, lighting: duo|studio, shot: closeup|full, grade: cine")
    if outfit and (not base or outfit not in OUTFITS):
        raise ValueError("--outfit needs --base male|female and one of: " + ", ".join(OUTFITS))
    if env not in (None, "none", "neon-street", "office"):
        raise ValueError("env: neon-street or office")
    if fg_prop and not Path(fg_prop).exists():
        raise FileNotFoundError(fg_prop)
    pr = PRESETS[preset]
    W0, H0 = SIZES[size]
    W, H = int(W0 * pr["scale"]) // 2 * 2, int(H0 * pr["scale"]) // 2 * 2
    blender = find_blender()
    if model and not Path(model).exists():
        raise FileNotFoundError(model)
    anim_model = None
    hair_files = []
    if hair:
        if not base:
            raise ValueError("--hair needs --base male|female")
        for h in str(hair).split(","):
            h = h.strip()
            if not h:
                continue
            hits = list((Path.home() / ".o1montage" / "assets" / "ubc").glob(f"**/Rigged to Head Bone/**/{h}.gltf")) if True else []
            ensure_base_character(base)
            hits = list((Path.home() / ".o1montage" / "assets" / "ubc").glob(f"**/Rigged to Head Bone/**/{h}.gltf"))
            if not hits:
                raise ValueError(f"unknown hair '{h}'. Available: Hair_SimpleParted, Hair_Buzzed, Hair_BuzzedFemale, Hair_Buns, Hair_Long, Hair_Beard (comma to combine, e.g. Hair_Buzzed,Hair_Beard)")
            hair_files.append(str(hits[0]))
    if base:
        base = ensure_base_character(base)
        ensure_character()
        anim_model = str(Path.home() / ".o1montage" / "assets" / "Animation Library[Standard]" / "Unreal Engine" / "AL_Standard.fbx")
        model = base
    model = model or ensure_character()
    n = int(round(seconds * pr["fps"]))
    tmp = Path(tempfile.mkdtemp(prefix="o1char_"))
    signs = []
    screens = []
    if env == "office":
        from PIL import Image, ImageDraw
        if screen_image:
            if not Path(screen_image).exists():
                raise FileNotFoundError(screen_image)
            screens.append(str(screen_image))
        else:
            rs = __import__("random").Random(3)
            for k in range(3):
                im = Image.new("RGB", (640, 360), (14, 22, 30))
                d = ImageDraw.Draw(im)
                d.rectangle((0, 0, 640, 36), fill=(14, 58, 67))
                for j in range(5 + k):
                    h = rs.randint(40, 220)
                    d.rectangle((40 + j * 70, 330 - h, 90 + j * 70, 330), fill=[(255, 138, 112), (143, 214, 196), (247, 242, 231)][j % 3])
                for j in range(4):
                    d.rectangle((420, 60 + j * 22, 420 + rs.randint(80, 190), 70 + j * 22), fill=(120, 150, 160))
                pth = tmp / f"screen{k}.png"
                im.save(pth)
                screens.append(str(pth))
    if env == "neon-street":
        for i, ln in enumerate([x.strip() for x in (sign or "01 WORLD|OPEN 24H").split("|") if x.strip()][:4]):
            im = render_word(ln, "NotoKufiArabic-Black.ttf", 220, fill=(255, 255, 255), pad=24)
            pth = tmp / f"sign{i}.png"
            from PIL import Image
            Image.fromarray(im).save(pth)
            signs.append({"png": str(pth), "w": im.shape[1], "h": im.shape[0]})
    params = dict(width=W, height=H, fps=pr["fps"], frames=n, out_dir=str(tmp / "frames"), samples=pr["samples"],
                  transparent=bool(transparent), model=str(model), anim_model=anim_model, hair=hair_files, hair_color=hair_color, style=style, outfit=outfit, outfit_colors=[c.strip() for c in (outfit_colors or "").split(",")] if outfit_colors else [], env=env if env != "none" else None, signs=signs, screens=screens, lighting=lighting, shot=shot, fg_prop=str(fg_prop) if fg_prop else None, grade=grade, anim=anim, action_fps=30, body=body, ground=ground, bg=bg,
                  lens=lens, focus_z=0.9, distance=3.5, move=move, hdri=ensure_hdri() if hdri else None, dist_k=2.0)
    (tmp / "p.json").write_text(json.dumps(params))
    cmd = [blender, "-b", "-noaudio", "-P", str(SCENES / "character.py"), "--", str(tmp / "p.json")]
    if shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a"] + cmd
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    nf = len(list((tmp / "frames").glob("f_*.png")))
    if "O1_ERR" in r.stdout:
        raise ValueError(next(l for l in r.stdout.splitlines() if "O1_ERR" in l).replace("O1_ERR ", ""))
    if "O1_BLENDER_DONE" not in r.stdout or nf < n:
        raise RuntimeError("Blender render failed:\n" + "\n".join(r.stdout.splitlines()[-15:]))
    secs = time.time() - t0
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    if transparent:
        shutil.copytree(tmp / "frames", str(out) + "_frames", dirs_exist_ok=True)
    run([ffmpeg(), "-y", "-v", "error", "-framerate", str(pr["fps"]), "-i", str(tmp / "frames" / "f_%04d.png"),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])
    if not keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"out": str(out), "frames": nf, "render_seconds": round(secs, 1), "sec_per_frame": round(secs / max(nf, 1), 2), "size": f"{W}x{H}", "fps": pr["fps"], "anim": anim}


UBC_ID = ("quaternius", "universal-base-characters", "15861669")
BASES = {"male": "Superhero_Male_FullBody.gltf", "female": "Superhero_Female_FullBody.gltf"}


def ensure_base_character(which):
    """Quaternius Universal Base Characters (CC0): a human body on the same rig as the animation library. Cached download."""
    if which not in BASES:
        raise ValueError(f"base must be one of: {', '.join(BASES)}")
    d = Path.home() / ".o1montage" / "assets"
    root = d / "ubc"
    hit = list(root.glob("**/" + BASES[which])) if root.exists() else []
    if not hit:
        import urllib.request
        d.mkdir(parents=True, exist_ok=True)
        # itch.io free download flow (public, no account): page -> download url -> file url
        import re as _re, http.cookiejar, urllib.parse
        cj = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        op.addheaders = [("User-Agent", "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36")]
        user, slug, uid = UBC_ID
        base = f"https://{user}.itch.io/{slug}"
        def csrf(html):
            return _re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)
        def post(url, data, ref=None):
            rq = urllib.request.Request(url, urllib.parse.urlencode(data).encode(), {"X-CSRFToken": data["csrf_token"], **({"Referer": ref} if ref else {})})
            return json.load(op.open(rq))
        c1 = csrf(op.open(base).read().decode("utf8", "ignore"))
        du = post(base + "/download_url", {"csrf_token": c1})["url"]
        c2 = csrf(op.open(du).read().decode("utf8", "ignore"))
        fu = post(f"{base}/file/{uid}", {"csrf_token": c2, "upload_id": uid, "source": "game_download"}, du)["url"]
        z = d / "UBC.zip"
        urllib.request.urlretrieve(fu, z)
        import zipfile
        zipfile.ZipFile(z).extractall(root)
        hit = list(root.glob("**/" + BASES[which]))
        if not hit:
            raise FileNotFoundError("base character not found after download")
    return str(hit[0])
