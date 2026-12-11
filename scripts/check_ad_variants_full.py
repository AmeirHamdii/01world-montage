"""Render every ad variant in full and measure each file: length, size, zoom, colour direction, black frames.

Reads the rendered files themselves, so the numbers in the table come from the video, not from the request.
Run:  python scripts/check_ad_variants_full.py [--shots DIR]
"""
from __future__ import annotations

import argparse
import json
import re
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


def ffmpeg_duration(path) -> float:
    from o1montage.common import ffmpeg
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr.decode("utf-8", "replace"))
    if not m:
        return 0.0
    h, mi, s = int(m[1]), int(m[2]), float(m[3])
    return round(h * 3600 + mi * 60 + s, 2)


def frame_at(path, t, out):
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(path),
                    "-frames:v", "1", str(out)], check=True)
    return out


def widest_run(img) -> int:
    """The widest stretch of one colour across the middle of the frame: a pushed-in picture draws it wider."""
    im = img.convert("RGB")
    w, h = im.size
    y = h // 2

    row = [im.getpixel((x, y)) for x in range(w)]
    best, run, base = 0, 1, row[0]
    for x in range(1, w):
        px = row[x]
        near = sum(abs(px[j] - base[j]) for j in range(3)) < 90   # same colour, grading included
        if near:
            run += 1
        else:
            best = max(best, run)
            run, base = 1, px
    return max(best, run)


def black_runs(path) -> int:
    from o1montage.common import ffmpeg
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path), "-vf", "blackdetect=d=0.05:pix_th=0.10",
                        "-an", "-f", "null", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return len(re.findall(r"black_start", r.stderr.decode("utf-8", "replace")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="fullshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    from o1montage import timeline as T, timeline_render as R, export_settings as ES, ad_variants as AV
    from o1montage.common import ffmpeg
    from PIL import Image, ImageDraw, ImageFont

    work = Path(tempfile.mkdtemp(prefix="varfull-"))
    src = work / "src.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=540x960:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "18", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)

    d = T.new(540, 960, 30)
    m = T.add_media(d, str(src), "video", 18.0)
    T.add_clip(d, "V1", m, 0.0, 0.0, 18.0)
    T.add_clip(d, "A1", m, 0.0, 0.0, 18.0)
    rows = AV.save_all(d, AV.plan(d, 10), work)

    results = []
    for row in rows:
        doc = json.loads(Path(row["file"]).read_text(encoding="utf-8"))
        out = work / f"v{row['i']:02d}.mp4"
        R.render(doc, out)
        info = ES.probe(out)
        dur = ffmpeg_duration(out)
        promised = round(T.duration(doc), 2)
        mid = frame_at(out, 1.0, work / f"f{row['i']:02d}.png")   # the same moment in the source for every variant
        last = frame_at(out, max(0.1, dur - 0.15), work / f"l{row['i']:02d}.png")   # where the push-in is at full strength
        im = Image.open(mid).convert("RGB")
        px = list(im.resize((48, 48)).getdata())
        lum = round(sum(sum(p) / 3 for p in px) / len(px), 1)
        rb = round(sum(p[0] - p[2] for p in px) / len(px), 1)
        results.append({**{k: row[k] for k in ("i", "short", "secs", "zoom", "warm")},
                        "promised": promised, "actual": dur, "w": info["w"], "h": info["h"],
                        "lum": lum, "r_minus_b": rb, "run": widest_run(im),
                        "run_last": widest_run(Image.open(last).convert("RGB")), "frame_last": str(last),
                        "black": black_runs(out),
                        "size_mb": round(out.stat().st_size / 1e6, 2), "file": str(out),
                        "frame": str(mid)})

    # ---- checks on the rendered files ----
    check("all ten rendered", len(results) == 10)
    check("every file is the project size", all(r["w"] == 540 and r["h"] == 960 for r in results),
          str({(r["w"], r["h"]) for r in results}))
    worst = max(abs(r["actual"] - r["promised"]) for r in results)
    check("every length is the promised one", worst <= 0.25, f"worst gap {worst:.2f}s")
    check("no black stretch in any file", all(r["black"] == 0 for r in results),
          str([r["black"] for r in results]))
    check("no frame is black", all(12 < r["lum"] < 245 for r in results), str([r["lum"] for r in results]))

    # the decisive test: which enlargement of the plain frame matches the pushed-in one?
    def best_scale(plain_path, zoom_path):
        a = Image.open(plain_path).convert("L")
        b = Image.open(zoom_path).convert("L").resize((96, 96))
        w, h = a.size
        best, best_d = None, 1e9
        for s in (1.0, 1.05, 1.10, 1.15, 1.18, 1.25, 1.35):
            cw, ch = int(w / s), int(h / s)
            crop = a.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).resize((96, 96))
            pa, pb = list(crop.getdata()), list(b.getdata())
            ma, mb = sum(pa) / len(pa), sum(pb) / len(pb)     # ignore the grade, compare the geometry
            d = sum(abs((x - ma) - (y - mb)) for x, y in zip(pa, pb)) / len(pa)
            if d < best_d:
                best, best_d = s, d
        return best

    groups = {}
    for r in results:
        groups.setdefault(r["secs"], []).append(r)
    ok_zoom, compared = [], 0
    for secs, rs in sorted(groups.items()):
        rs = sorted(rs, key=lambda r: r["zoom"])
        if len(rs) < 2 or rs[-1]["zoom"] == 1.0:
            continue
        got = best_scale(rs[0]["frame_last"], rs[-1]["frame_last"])
        want = rs[-1]["zoom"]
        ok_zoom.append(abs(got - want) <= 0.06)
        compared += 1
        print(f"  {secs:g}s group: {rs[-1]['short']} asked for {int(round((want-1)*100))}%, the picture matches {int(round((got-1)*100))}%")
    check("the push-in really enlarges the picture", all(ok_zoom) and compared >= 3, f"{compared} length groups")

    warm_r = next((r["r_minus_b"] for r in results if r["zoom"] == 1.0 and r["warm"] == 0.15), None)
    bal_r = next((r["r_minus_b"] for r in results if r["zoom"] == 1.0 and r["warm"] == 0.0), None)
    cold_r = next((r["r_minus_b"] for r in results if r["zoom"] == 1.0 and r["warm"] == -0.1), None)
    check("colour moves the right way (warm above cold)", warm_r > bal_r > cold_r,
          f"warm {warm_r} > balanced {bal_r} > cold {cold_r}")

    # ---- the table ----
    print("\n| # | مطلوب | فعلي | المقاس | الحجم | السطوع | R−B | أعرض شريط | سودة |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r in results:
        print(f"| {r['short']} | {r['promised']}s | {r['actual']}s | {r['w']}x{r['h']} | {r['size_mb']} MB | {r['lum']} | {r['r_minus_b']} | {r['run_last']}px | {r['black']} |")
    (shots / "ad_variants_measured.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- one picture of all ten frames ----
    cell_w, cell_h, cols = 292, 519, 5
    grid = Image.new("RGB", (cell_w * cols + 8, (cell_h + 28) * 2 + 8), (14, 58, 67))
    dr = ImageDraw.Draw(grid)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except Exception:
        font = ImageFont.load_default()
    for n, r in enumerate(results):
        x, y = (n % cols) * cell_w + 4, (n // cols) * (cell_h + 28)
        im = Image.open(r["frame"]).convert("RGB").resize((cell_w - 8, cell_h))
        grid.paste(im, (x, y + 26))
        label = f"v{r['i']:02d}  {r['actual']}s  zoom {int(round((r['zoom']-1)*100))}%  lum {r['lum']}  run {r['run_last']}px"
        dr.text((x + 4, y + 6), label, fill=(247, 242, 231), font=font)
    grid.save(shots / "m6_ad_variants_all.png")
    print(f"shots: {shots}")
    print("RESULT " + ("OK" if not FAILS else "FAILED: " + ", ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
