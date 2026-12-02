"""Depth-scene stories: still images become 2.5D camera moves ("one world": one grade, one dust, one sound bed).
Free tools only. Depth comes from Depth Anything V2 small (Apache-2.0, ONNX, CPU). Without the model a plain
top-to-bottom depth ramp is used and a warning says so. Not done: inpainting behind near layers (edges can stretch)."""
from __future__ import annotations
import hashlib, json, math, re, subprocess, urllib.request
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from .common import CACHE, log, ffmpeg, run

MODEL_URL = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model_quantized.onnx"
MODEL_SHA256 = "fcf51f1b230362b28690bb9d1809bf0431f29cad20534e3f589bd7285547f20d"
TRANSITIONS = ("pushthrough", "dissolve", "cut")
ORIGIN_RISK = ("unsplash", "flickr", "pexels", "pixabay", "shutterstock", "getty")
_FONT = Path(__file__).resolve().parent.parent / "fonts" / "NotoKufiArabic-Bold.ttf"
_NUM = re.compile(r"[0-9\u0660-\u0669%]|\b(?:always|never|best|first|only|أكتر|أحسن|أول|دايما|ابدا)\b", re.I)


def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ---------- rules that protect the user ----------
def check_scenes(scenes, strict=True):
    """Caption rule: a factual claim needs a source line or neutral wording. Returns warnings; raises when `strict` and a scene
    marked claim=true has no source. Assets with a third-party origin are flagged 'verify origin before publish'."""
    warns = []
    for i, s in enumerate(scenes, 1):
        line = s.get("line", "")
        if s.get("claim") and not s.get("claim_source"):
            msg = f"scene {i}: the caption states a fact but has no claim_source. Add a source line or use neutral wording"
            if strict:
                raise ValueError(msg)
            warns.append(msg)
        elif not s.get("claim") and _NUM.search(line) and not s.get("claim_source"):
            warns.append(f"scene {i}: the caption has a number or absolute word. If it is a fact, set claim=true with claim_source, or reword it neutrally")
        a = s.get("asset", {}) or {}
        blob = " ".join(str(a.get(k, "")) for k in ("title", "page", "source_url")).lower()
        if not a.get("license"):
            warns.append(f"scene {i}: image has no license recorded. Log source and license before publishing")
        if a.get("third_party_origin") or any(h in blob for h in ORIGIN_RISK):
            a["origin_flag"] = "verify origin before publish"
            warns.append(f"scene {i}: image has a third-party origin. Verify origin before publish, or keep a credit line")
    return warns


# ---------- depth ----------
_SESS = {}


def _model_path():
    p = CACHE / "depth_anything_v2_small_q.onnx"
    if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() != MODEL_SHA256:
        p.unlink()
    if not p.exists():
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(MODEL_URL, tmp)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != MODEL_SHA256:
            tmp.unlink()
            raise RuntimeError("depth model checksum mismatch")
        tmp.replace(p)
    return p


def depth_map(img_bgr, size=518):
    """1 = near, 0 = far. Falls back to a vertical ramp (with a warning) when the model or onnxruntime is unavailable."""
    h, w = img_bgr.shape[:2]
    try:
        if "s" not in _SESS:
            import onnxruntime as ort
            _SESS["s"] = ort.InferenceSession(str(_model_path()), providers=["CPUExecutionProvider"])
        sess = _SESS["s"]
        s = size / min(h, w)
        nh, nw = int(round(h * s / 14)) * 14, int(round(w * s / 14)) * 14
        x = cv2.resize(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB), (nw, nh), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
        x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
        o = sess.run(None, {sess.get_inputs()[0].name: x})[0][0]
        o = cv2.resize(o, (w, h), interpolation=cv2.INTER_CUBIC)
        lo, hi = np.percentile(o, 1), np.percentile(o, 99)
        return np.clip((o - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)
    except Exception as e:
        log(f"WARNING: depth model unavailable ({e}); using a plain top-to-bottom depth ramp. Parallax will look flat.")
        return np.tile(np.linspace(0, 1, h, dtype=np.float32)[:, None], (1, w))


# ---------- renderer ----------
class World:
    def __init__(self, scenes, W=720, H=1280, fps=24, transition="pushthrough", tr=0.9, match=True, seed=5):
        if transition not in TRANSITIONS:
            raise ValueError(f"transition must be one of {TRANSITIONS}")
        self.W, self.H, self.fps, self.transition, self.match = W, H, fps, transition, match
        self.scenes = scenes; n = len(scenes)
        self.tr = 0.0 if transition == "cut" else tr
        self.dur = [float(s.get("duration", 4.5)) for s in scenes]
        self.start = [sum(self.dur[:i]) - self.tr * i for i in range(n)]
        self.total = sum(self.dur) - self.tr * (n - 1)
        self.imgs, self.deps = [], []
        for s in scenes:
            im = cv2.imread(str(s["image"]))
            if im is None:
                raise ValueError(f"cannot read image {s['image']}")
            d = depth_map(im)
            k = 1.5 * H / im.shape[0]
            im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            d = cv2.GaussianBlur(cv2.resize(d, (im.shape[1], im.shape[0])), (0, 0), 9)
            self.imgs.append(im.astype(np.float32)); self.deps.append(d)
        self.YY, self.XX = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vig = (1 - 0.5 * (((self.XX - W / 2) / (W / 2)) ** 2 * .6 + ((self.YY - H / 2) / (H / 2)) ** 2 * .5)).astype(np.float32)[..., None]
        r = np.random.default_rng(seed)
        self.dust = [(r.uniform(0, W), r.uniform(0, H), r.uniform(.2, 1), r.uniform(.6, 2.2)) for _ in range(70)]
        self.font = ImageFont.truetype(str(_FONT), 70, layout_engine=ImageFont.Layout.RAQM)

    def _cam(self, k, u):
        W, H = self.W, self.H; im, d = self.imgs[k], self.deps[k]; ih, iw = im.shape[:2]
        dirn = 1 if k % 2 == 0 else -1
        z = (1 + 0.10 * _ease(u)) if k % 3 != 1 else (1.10 - 0.10 * _ease(u))
        if k > 0 and self.transition == "pushthrough":
            z *= 1 + 0.28 * (1 - _ease(u / 0.22))   # settles from a push-in, matching the outgoing push
        cx = iw / 2 + dirn * (-1 + 2 * u) * iw * 0.12; cy = ih / 2 if len(self.imgs) < 4 or k != 3 else ih * 0.66
        cy = min(max(cy, H / 2 / z + 40), ih - H / 2 / z - 40)
        bx = np.clip(cx + (self.XX - W / 2) / z, 0, iw - 1).astype(np.float32); by = np.clip(cy + (self.YY - H / 2) / z, 0, ih - 1).astype(np.float32)
        dd = cv2.remap(d, bx, by, cv2.INTER_LINEAR)
        sh = dirn * (-1 + 2 * u) * 52 * (3.0 * dd ** 2 - 0.30) + dirn * u * 22 * (dd < 0.06).astype(np.float32)   # sky / mid / foreground, about 3x speed spread
        zz = (dd - 0.35) * 0.05 * _ease(u)
        sx = np.clip(bx + sh - (self.XX - W / 2) * zz, 0, iw - 1).astype(np.float32); sy = np.clip(by - (self.YY - H / 2) * zz, 0, ih - 1).astype(np.float32)
        out = cv2.remap(im, sx, sy, cv2.INTER_LINEAR)
        hz = (1 - dd)[..., None] ** 2 * 0.16
        return out * (1 - hz) + np.array([200, 215, 235], np.float32) * hz, dd

    def _dust(self, t, dd):
        L = np.zeros((self.H, self.W, 3), np.float32)
        for x, y, dp, r in self.dust:
            px = (x + t * (18 + 60 * dp)) % self.W; py = (y - t * (6 + 14 * dp) + math.sin(t * .8 + x) * 10) % self.H
            if dd[int(py), int(px)] < dp * 0.55 - 0.1:
                continue
            cv2.circle(L, (int(px), int(py)), max(1, int(r * dp + .5)), (188, 180, 172), -1, cv2.LINE_AA)
        return cv2.GaussianBlur(L, (0, 0), 1.1) * 0.55

    def _match(self, f):
        # per-scene sky/colour matching: pull every scene toward one shared mean and spread
        m = f.reshape(-1, 3).mean(0); sd = f.reshape(-1, 3).std(0) + 1e-3
        g = (f - m) / sd * np.array([58, 58, 60], np.float32) + np.array([105, 128, 160], np.float32)
        return f * 0.35 + g * 0.65

    def _grade(self, f, t):
        if self.match:
            f = self._match(f)
        lum = f.mean(axis=2, keepdims=True) / 255
        f = (f - 118) * 1.16 + 112
        f += np.array([-6, 6, 16], np.float32) * lum + np.array([10, 3, -6], np.float32) * (1 - lum)
        f *= self.vig; gray = f.mean(axis=2, keepdims=True); f = gray + (f - gray) * 1.12
        g = np.random.default_rng(int(t * self.fps)).normal(0, 1, (self.H, self.W)).astype(np.float32)
        return np.clip(f + (cv2.GaussianBlur(g, (0, 0), .7) * 7)[..., None], 0, 255)

    def _scene(self, k, t):
        f, dd = self._cam(k, t / self.dur[k])
        return f + self._dust(t + k * 3, dd)

    def _text(self, line, a, rise):
        W, H = self.W, self.H
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        font = self.font
        if "\n" in line:   # explicit lines: the largest size at which every line stays on one row
            for sz in range(62, 40, -2):
                font = ImageFont.truetype(str(_FONT), sz, layout_engine=ImageFont.Layout.RAQM)
                if all(d.textbbox((0, 0), p, font=font)[2] <= W - 60 for p in line.split("\n")):
                    break
        rows = []
        for para in line.split("\n"):
            cur = ""
            for wd in para.split():
                tr = (cur + " " + wd).strip()
                if cur and d.textbbox((0, 0), tr, font=font)[2] > W - 60:
                    rows.append(cur); cur = wd
                else:
                    cur = tr
            rows.append(cur)
        y0 = int(H * 0.68) + int(rise) - (len(rows) - 1) * 42
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for r, row in enumerate(rows):
            x = (W - d.textbbox((0, 0), row, font=font)[2]) // 2
            sd.text((x, y0 + r * 92 + 4), row, font=font, fill=(20, 10, 5, int(170 * a)))
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        for r, row in enumerate(rows):
            x = (W - d.textbbox((0, 0), row, font=font)[2]) // 2
            d.text((x, y0 + r * 92), row, font=font, fill=(255, 246, 232, int(255 * a)))
        return Image.alpha_composite(sh, lay)

    def frame(self, T):
        n = len(self.scenes); W, H = self.W, self.H
        k = max(i for i in range(n) if T >= self.start[i] - 1e-9); t = T - self.start[k]
        f = self._scene(k, t); tin = self.dur[k] - self.tr
        if k < n - 1 and self.tr > 0 and t > tin:
            q = _ease((t - tin) / self.tr); g = self._scene(k + 1, t - tin)
            if self.transition == "pushthrough":
                zf = 1 + 0.55 * q
                f = cv2.warpAffine(f, np.float32([[zf, 0, (1 - zf) * W / 2], [0, zf, (1 - zf) * H / 2]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
                f = cv2.GaussianBlur(f, (0, 0), 1 + 9 * q); g = cv2.GaussianBlur(g, (0, 0), 1 + 9 * (1 - q))
                w = _ease((q - 0.25) / 0.5)
            else:
                w = q
            f = f * (1 - w) + g * w
        f = self._grade(f, T)
        line = self.scenes[k].get("line", "")
        a = _ease((t - 0.6) / 0.6) * ((1 - _ease((t - (self.dur[k] - self.tr - 0.2)) / 0.5)) if k < n - 1 else 1)
        if line and a > 0.01:
            lay = self._text(line, a, (1 - _ease((t - 0.6) / 0.7)) * 26)
            im = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)[..., ::-1]).convert("RGBA")
            f = np.array(Image.alpha_composite(im, lay).convert("RGB"))[..., ::-1]
        return np.clip(f, 0, 255).astype(np.uint8)


def sound_bed(path, seconds, sr=48000, seed=3):
    """Original wind bed made in code (no third-party audio, no license question)."""
    import scipy.signal as sg, scipy.io.wavfile as wf
    n = int(sr * seconds); r = np.random.default_rng(seed); t = np.arange(n) / sr
    b, a = sg.butter(2, [200 / (sr / 2), 1400 / (sr / 2)], "band"); y = sg.lfilter(b, a, r.normal(0, 1, n))
    y *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 7.0 + 1.0) * np.sin(2 * np.pi * t / 3.1)
    y = y / np.abs(y).max() * 0.27 + 0.03 * np.sin(2 * np.pi * 55 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9))
    y *= np.minimum(1, t / 1.5) * np.minimum(1, (seconds - t) / 2.0)
    y = y / np.abs(y).max() * 0.5
    wf.write(str(path), sr, np.stack([y, y], 1).astype(np.float32))


def render(spec, out, size="720x1280", fps=24, transition="pushthrough", match_colors=True, audio=None, strict=True, progress=None):
    """spec: {"scenes":[{"image","line","duration","claim","claim_source","asset":{"title","page","source_url","license","author"}}]}.
    Writes out (mp4 with audio at 48 kHz, -14 LUFS, true peak -1.5 dBFS) and out.assets.json (source, license, flags per image)."""
    scenes = spec["scenes"] if isinstance(spec, dict) else spec
    if not scenes:
        raise ValueError("no scenes")
    warns = check_scenes(scenes, strict=strict)
    for w in warns:
        log("WARNING: " + w)
    W, H = (int(v) for v in size.lower().split("x"))
    wd = World(scenes, W, H, fps, transition, match=match_colors)
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    tmp_v = out.with_suffix(".v.mp4"); tmp_a = out.with_suffix(".bed.wav")
    p = subprocess.Popen([ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", str(tmp_v)], stdin=subprocess.PIPE)
    nf = int(wd.total * fps)
    for i in range(nf):
        p.stdin.write(wd.frame(i / fps).tobytes())
        if progress and i % 24 == 0:
            progress(i / nf)
    p.stdin.close(); p.wait()
    if audio:
        src = ["-i", str(audio)]
    else:
        sound_bed(tmp_a, wd.total); src = ["-i", str(tmp_a)]
    run([ffmpeg(), "-y", "-v", "error", "-i", str(tmp_v), *src, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-t", f"{wd.total:.3f}", str(out)])
    tmp_v.unlink(missing_ok=True); tmp_a.unlink(missing_ok=True)
    log_p = Path(str(out) + ".assets.json")
    log_p.write_text(json.dumps([{"image": str(s["image"]), "line": s.get("line", ""), "asset": s.get("asset", {}), "claim_source": s.get("claim_source")} for s in scenes],
                                indent=1, ensure_ascii=False), encoding="utf-8")
    return {"output": str(out), "duration": round(wd.total, 2), "scenes": len(scenes), "assets_log": str(log_p), "warnings": warns}
