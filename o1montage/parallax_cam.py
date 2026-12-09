"""Tuned depth-scene camera for parallax stories (v5).

Changes against parallax.World, each one found by measurement:
1. The depth offset is a smooth field, so a depth edge cannot produce a vertical seam
   (on a hard depth step the per-column jump in the sampling offset drops from 23.5 px to 1.8 px).
2. The push-through transition actually blends. In parallax.World the blend branch never ran, so every
   scene boundary was a hard cut (largest frame-to-frame change 55); with the overlap it is 16.
3. One deliberate camera move per scene: no settle push-in, no dolly, 3% slow zoom, single lateral track.
4. Captions fade in after the transition and out before the next one, and the shadow sits under the glyphs
   instead of 4 px below them (the offset shadow read as a second, shifted copy at low alpha).

Depth still comes from parallax.depth_map (Depth Anything V2 small, Apache-2.0, CPU).
"""
from __future__ import annotations
import subprocess
from pathlib import Path
import json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from .parallax import World, _ease as E, _FONT, depth_map, check_scenes, sound_bed, log
from .common import ffmpeg, run

class W5:
    def __init__(self, scenes, W, H, fps=24, transition='pushthrough',
                 amp=0.045, zoom=0.03, tilt=0.0, disp_blur=0.030,
                 push=0.30, tblur=5.0, tr=1.0, seed=5, seamfix=True):
        self.W, self.H, self.fps, self.transition = W, H, fps, transition
        self.match = True
        self.scenes = scenes; n = len(scenes)
        self.tr = tr if transition != 'cut' else 0.0
        self.dur = [float(s.get('duration', 4.5)) for s in scenes]
        self.start = [sum(self.dur[:i]) - self.tr * i for i in range(n)]
        self.total = sum(self.dur) - self.tr * (n - 1)
        self.imgs, self.deps = [], []
        for s in scenes:
            p = str(s['image']); im = cv2.imread(p)
            d = depth_map(im)
            k = 1.5 * H / im.shape[0]
            im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            d = cv2.GaussianBlur(cv2.resize(d, (im.shape[1], im.shape[0])), (0, 0), 9)
            self.imgs.append(im.astype(np.float32)); self.deps.append(d)
        self.YY, self.XX = np.mgrid[0:H, 0:W].astype(np.float32)
        self.vig = (1 - 0.5 * (((self.XX - W / 2) / (W / 2)) ** 2 * .6 + ((self.YY - H / 2) / (H / 2)) ** 2 * .5)).astype(np.float32)[..., None]
        r = np.random.default_rng(seed)
        self.dust = [(r.uniform(0, W), r.uniform(0, H), r.uniform(.2, 1), r.uniform(.6, 2.2)) for _ in range(70)]
        self.font = ImageFont.truetype(str(_FONT), max(28, int(70 * W / 720)), layout_engine=ImageFont.Layout.RAQM)
        self.amp, self.zoom, self.tilt = amp, zoom, tilt
        self.disp_blur, self.push, self.tblur, self.seamfix = disp_blur, push, tblur, seamfix

    def _cam(self, k, u):
        W, H = self.W, self.H; im, d = self.imgs[k], self.deps[k]; ih, iw = im.shape[:2]
        dirn = 1 if k % 2 == 0 else -1
        z = 1 + self.zoom * E(u)
        cx = iw / 2 + dirn * (-1 + 2 * u) * iw * 0.11
        cy = ih / 2 if (len(self.imgs) < 4 or k != 3) else ih * 0.66
        if self.tilt:
            cy += self.tilt * ih * (-1 + 2 * u)
        cy = min(max(cy, H / 2 / z + 40), ih - H / 2 / z - 40)
        bx = np.clip(cx + (self.XX - W / 2) / z, 0, iw - 1).astype(np.float32)
        by = np.clip(cy + (self.YY - H / 2) / z, 0, ih - 1).astype(np.float32)
        dd = cv2.remap(d, bx, by, cv2.INTER_LINEAR)
        sh = dirn * (-1 + 2 * u) * self.amp * W * (3.0 * dd ** 2 - 0.30)
        if self.seamfix and self.disp_blur:
            sh = cv2.GaussianBlur(sh, (0, 0), self.disp_blur * W)
        sx = np.clip(bx + sh, 0, iw - 1).astype(np.float32)
        out = cv2.remap(im, sx, by, cv2.INTER_LINEAR)
        hz = (1 - dd)[..., None] ** 2 * 0.16
        return out * (1 - hz) + np.array([200, 215, 235], np.float32) * hz, dd

    def _scene_at(self, k, tc):
        f, dd = self._cam(k, tc / self.dur[k])
        return f + self._dust(tc + k * 3, dd)

    def _text(self, line, a, rise):
        """Same text layout as parallax.World, but the shadow sits under the glyphs instead of 4 px below them.
        At low alpha the offset shadow read as a second, slightly shifted copy of the line."""
        W, H = self.W, self.H
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        font = self.font
        if "\n" in line:
            for sz in range(int(62 * W / 720), int(40 * W / 720), -2):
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
        step = int(92 * W / 720); y0 = int(H * 0.68) + int(rise) - (len(rows) - 1) * int(42 * W / 720)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for r, row in enumerate(rows):
            x = (W - d.textbbox((0, 0), row, font=font)[2]) // 2
            sd.text((x, y0 + r * step), row, font=font, fill=(20, 10, 5, int(170 * a * a)))
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        for r, row in enumerate(rows):
            x = (W - d.textbbox((0, 0), row, font=font)[2]) // 2
            d.text((x, y0 + r * step), row, font=font, fill=(255, 246, 232, int(255 * a)))
        return Image.alpha_composite(sh, lay)

    _dust = World._dust
    _match = World._match
    _grade = World._grade


    def frame(self, T):
        n = len(self.scenes); W, H = self.W, self.H
        k = max(i for i in range(n) if T >= self.start[i] - 1e-9); t = T - self.start[k]
        tc = t + (self.tr if k > 0 else 0.0)   # camera clock runs tr ahead so the move is continuous across the cut
        f = self._scene_at(k, tc)
        if k > 0 and self.tr > 0 and t < self.tr:      # real overlap: the tail of the previous scene blends in
            q = E(t / self.tr)
            prev = self._scene_at(k - 1, self.dur[k - 1] - self.tr + t)
            if self.transition == 'pushthrough':
                zf = 1 + self.push * q
                prev = cv2.warpAffine(prev, np.float32([[zf, 0, (1 - zf) * W / 2], [0, zf, (1 - zf) * H / 2]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
                prev = cv2.GaussianBlur(prev, (0, 0), 1 + self.tblur * q)
                f = cv2.GaussianBlur(f, (0, 0), 1 + self.tblur * (1 - q))
                w = E((q - 0.15) / 0.55)
            else:
                w = q
            f = prev * (1 - w) + f * w
        f = self._grade(f, T)
        line = self.scenes[k].get('line', '')
        in0 = (self.tr + 0.45) if k > 0 else 0.55
        a = E((t - in0) / 0.55)
        if k < n - 1:
            a *= 1 - E((t - (self.dur[k] - 0.75)) / 0.45)
        if line and a > 0.01:
            lay = self._text(line, a, (1 - E((t - in0) / 0.7)) * 26)
            im = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
            f = np.array(Image.alpha_composite(im, lay).convert('RGB'))[..., ::-1]
        return np.clip(f, 0, 255).astype(np.uint8)

from PIL import Image


def render(spec, out, size="720x1280", fps=24, transition="pushthrough", audio=None, strict=True,
           amp=0.045, zoom=0.03, tilt=0.0, push=0.22, tblur=4.0, tr=1.0, progress=None):
    """Same contract as parallax.render with the v5 camera. Writes out and out.assets.json."""
    scenes = spec["scenes"] if isinstance(spec, dict) else spec
    if not scenes:
        raise ValueError("no scenes")
    warns = check_scenes(scenes, strict=strict)
    for w in warns:
        log("WARNING: " + w)
    W, H = (int(v) for v in size.lower().split("x"))
    wd = W5(scenes, W, H, fps, transition, amp=amp, zoom=zoom, tilt=tilt, push=push, tblur=tblur, tr=tr)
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

