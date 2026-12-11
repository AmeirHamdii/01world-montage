"""Does a push-in still land on the right size, and does it keep the picture's detail?

Renders the same clip three ways: plain, pushed in through the fixed path, and pushed in through the old
half-size path, then compares sharpness against the ideal (the plain frame cropped and enlarged) and saves a
1:1 crop of each so the difference can be seen, not just measured.
Run:  python scripts/check_zoom_quality.py [--shots DIR]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FAILS: list[str] = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok:
        FAILS.append(name)


def sharpness(im) -> float:
    """Variance of the Laplacian: the higher it is, the more fine detail the frame kept."""
    w, h = im.size
    px = im.load()
    vals = []
    for y in range(1, h - 1, 2):
        for x in range(1, w - 1, 2):
            lap = (4 * px[x, y] - px[x - 1, y] - px[x + 1, y] - px[x, y - 1] - px[x, y + 1])
            vals.append(lap)
    m = sum(vals) / len(vals)
    return sum((v - m) ** 2 for v in vals) / len(vals)


def best_scale(plain, zoomed) -> float:
    a = plain.convert("L").resize((96, 96))
    b = zoomed.convert("L").resize((96, 96))
    w, h = plain.size
    best, best_d = None, 1e9
    for s in (1.0, 1.05, 1.10, 1.15, 1.18, 1.25, 1.35):
        cw, ch = int(w / s), int(h / s)
        crop = plain.convert("L").crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).resize((96, 96))
        pa, pb = list(crop.getdata()), list(b.getdata())
        ma, mb = sum(pa) / len(pa), sum(pb) / len(pb)
        d = sum(abs((x - ma) - (y - mb)) for x, y in zip(pa, pb)) / len(pa)
        if d < best_d:
            best, best_d = s, d
    return best


def ideal_zoom(plain, s=1.18):
    w, h = plain.size
    cw, ch = int(w / s), int(h / s)
    return plain.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).resize((w, h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="zoomshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    from o1montage import timeline as T, timeline_render as R
    from o1montage.common import ffmpeg
    from PIL import Image

    work = Path(tempfile.mkdtemp(prefix="zoomq-"))
    src = work / "src.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc2=size=1080x1920:rate=30", "-t", "3", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(src)], check=True)

    def build(w, h, zoomed):
        d = T.new(w, h, 30)
        m = T.add_media(d, str(src), "video", 3.0)
        cid = T.add_clip(d, "V1", m, 0.0, 0.0, 3.0)
        if zoomed:
            T.set_keyframe(d, cid, "scale", 0.0, 1.0)
            T.set_keyframe(d, cid, "scale", 2.95, 1.18)
        return d

    def old_path(w, h, out):
        """The half-size chain the renderer used before, kept here only to measure the difference."""
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                        "-vf", (f"scale={w // 2}:{h // 2}:force_original_aspect_ratio=decrease,"
                                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black@0,setsar=1,fps=30,format=yuva420p,"
                                f"zoompan=z='2*(1+0.18*on/89)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps=30"),
                        "-t", "3", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
        return out

    def busiest_block(im, n=4):
        """The block of the frame with the most detail, so the crops show texture instead of a flat area."""
        w, h = im.size
        bw, bh = w // n, h // n
        best, box = -1, (0, 0, bw, bh)
        for gy in range(n):
            for gx in range(n):
                b = (gx * bw, gy * bh, (gx + 1) * bw, (gy + 1) * bh)
                v = sharpness(im.crop(b).convert("L"))
                if v > best:
                    best, box = v, b
        return box

    def frame(path, t=2.9):
        f = work / (Path(path).stem + f"-{t}.png")
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t}", "-i", str(path),
                        "-frames:v", "1", str(f)], check=True)
        return Image.open(f).convert("RGB")

    crops = []
    for w, h in ((540, 960), (2160, 3840)):
        tag = f"{w}x{h}"
        plain = R.render(build(w, h, False), work / f"plain-{tag}.mp4")
        zoom = R.render(build(w, h, True), work / f"zoom-{tag}.mp4")
        old = old_path(w, h, work / f"old-{tag}.mp4")
        p, z, o = frame(plain), frame(zoom), frame(old)
        ideal = ideal_zoom(p)
        s_ideal, s_new, s_old = sharpness(ideal.convert("L")), sharpness(z.convert("L")), sharpness(o.convert("L"))
        got = best_scale(p, z)
        check(f"{tag}: the push-in lands on 18%", abs(got - 1.18) <= 0.06, f"matches {int(round((got - 1) * 100))}%")
        if w == 540:      # the export is the project size: this is where the old path threw detail away
            check(f"{tag}: the fixed path keeps far more detail than the old one", s_new > s_old * 2,
                  f"new {s_new:.1f} vs old {s_old:.1f} (+{100 * (s_new / s_old - 1):.0f}%), ideal {s_ideal:.1f}")
            check(f"{tag}: it reaches a good share of the ideal", s_new / s_ideal >= 0.45,
                  f"{s_new / s_ideal:.2f} of the ideal")
        else:             # a 4K export from a 1080 source: both paths enlarge, so only a regression would matter
            check(f"{tag}: no regression against the old path at 4K", s_new > s_old * 0.85,
                  f"new {s_new:.1f} vs old {s_old:.1f}, ideal {s_ideal:.1f}")
            check(f"{tag}: it is at least as detailed as the ideal", s_new / s_ideal >= 0.9,
                  f"{s_new / s_ideal:.2f} of the ideal")
        # a 1:1 crop of the middle, the three ways, for the eye
        box = busiest_block(p)
        crops.append((tag, o.crop(box), z.crop(box), ideal.crop(box)))

    ch = 300
    tile_w = crops[0][1].width * ch // crops[0][1].height
    grid = Image.new("RGB", (tile_w * 3 + 16, (ch + 22) * len(crops)), (30, 30, 30))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(grid)
    for r, (tag, o, z, ideal) in enumerate(crops):
        y = r * (ch + 22)
        dr.text((4, y + 4), f"{tag}   old path", fill=230)
        dr.text((tile_w + 10, y + 4), "fixed path", fill=230)
        dr.text((tile_w * 2 + 16, y + 4), "ideal (plain crop)", fill=230)
        grid.paste(o.resize((tile_w, ch)), (0, y + 20))
        grid.paste(z.resize((tile_w, ch)), (tile_w + 8, y + 20))
        grid.paste(ideal.resize((tile_w, ch)), (tile_w * 2 + 16, y + 20))
    grid.save(shots / "m7_zoom_quality.png")
    print(f"shots: {shots}")
    print("RESULT " + ("OK" if not FAILS else "FAILED: " + ", ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
