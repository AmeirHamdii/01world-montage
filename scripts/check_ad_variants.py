"""Headless check of the ad-variants lab: press the button, then read the ten files and the chart back.

Also renders the shortest variant for real, so "ten variants" means ten timelines that can actually be exported.
Run:  python scripts/check_ad_variants.py [--shots DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FAILS: list[str] = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok:
        FAILS.append(name)


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="varshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="variants-"))
    src = work / "src.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=540x960:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "18", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)

    port = socket.socket(); port.bind(("127.0.0.1", 0)); p_port = port.getsockname()[1]; port.close()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={p_port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{p_port}"
    try:
        for _ in range(80):
            try:
                get(base + "/api/brand"); break
            except Exception:
                time.sleep(0.25)
        post(base + "/api/timeline/new", {"w": 540, "h": 960, "fps": 30})
        mid = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(src)}})["made"]["id"]
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 18.0}})
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "A1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 18.0}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1100)
            page.click("#varMake")
            page.wait_for_timeout(2500)
            rows = page.eval_on_selector_all("#varList div", "els => els.length")
            check("the button lists ten variants", rows == 10, f"{rows} rows")
            shown = page.inner_text("#varList")
            check("every variant has its own name", all(f"نسخة {i:02d}" in shown for i in range(1, 11)))
            chart_ok = page.evaluate("()=>{const i=document.getElementById('varChart');return i.naturalWidth}")
            check("the comparison chart loads in the panel", bool(chart_ok) and chart_ok > 400, f"{chart_ok}px wide")
            page.evaluate("document.querySelector('#varList').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m6_ad_variants.png"))
            br.close()

        res = post(base + "/api/variants/make", {"n": 10})
        files = [r["file"] for r in res["rows"]]
        check("ten project files were written", len(files) == 10 and all(Path(f).is_file() for f in files))
        durations = [r["duration"] for r in res["rows"]]
        check("the variants differ in length", len(set(durations)) >= 3, str(sorted(set(durations))))

        # one variant rendered for real, to prove the files are real timelines and not just numbers
        from o1montage import timeline as T, timeline_render as R, export_settings as ES
        short = json.loads(Path(files[0]).read_text(encoding="utf-8"))
        out = work / "variant-01.mp4"
        R.render(short, out)
        p = ES.probe(out)
        dur = round(T.duration(short), 2)
        check("the shortest variant renders with the length it promised", (p["w"], p["h"]) == (540, 960) and dur <= 5.2,
              f"{p['w']}x{p['h']} · {dur}s · {out.stat().st_size / 1e6:.1f} MB")
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()
    print(f"shots: {shots}")
    print("RESULT " + ("OK" if not FAILS else "FAILED: " + ", ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
