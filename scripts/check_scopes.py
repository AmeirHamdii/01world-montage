"""Headless check of M5 scopes: press the button in the page and compare what it shows with ffmpeg's own measurement.

Run:  python scripts/check_scopes.py [--shots DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import re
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


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode())


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def made_id(st):
    m = st.get("made")
    return m["id"] if isinstance(m, dict) else m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="scopesshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="scopecheck-"))
    from o1montage.common import ffmpeg
    src = work / "gradient.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "gradients=size=320x480:rate=24:c0=0x101010:c1=0xE0E0E0:x0=0:y0=0:x1=320:y1=480",
                    "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)

    port = free_port()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                get(base + "/api/timeline"); break
            except Exception:
                time.sleep(0.25)
        m1 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(src)}}))
        cid = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": m1, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(900)

            box = page.evaluate("""(cid)=>{const el=document.querySelector(`.clip[data-cid="${cid}"]`);
                const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}""", cid)
            page.mouse.click(box["x"], box["y"])
            page.wait_for_timeout(400)
            page.click("text=Scopes")
            page.wait_for_timeout(1200)

            shown = page.inner_text("#scInfo")
            bars = page.evaluate("document.querySelectorAll('#scInfo div div').length")
            check("the panel shows a luma range and an average", "Y" in shown and "avg" in shown, shown.replace("\n", " ")[:80])
            check("the panel draws the histogram", bars >= 8, f"{bars} bars")

            m = re.search(r"Y ([0-9.]+)–([0-9.]+) · avg ([0-9.]+)", shown)
            check("the numbers are readable", m is not None, shown.replace("\n", " ")[:80])
            if m:
                ymin, ymax, yavg = (float(x) for x in m.groups())
                out = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-ss", "0", "-t", "2", "-i", str(src),
                                      "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-"],
                                     capture_output=True, text=True)
                txt = out.stderr + out.stdout
                tmin = float(re.findall(r"signalstats\.YMIN=([0-9.]+)", txt)[-1])
                tavg = float(re.findall(r"signalstats\.YAVG=([0-9.]+)", txt)[-1])
                tmax = float(re.findall(r"signalstats\.YMAX=([0-9.]+)", txt)[-1])
                check("the panel's numbers are ffmpeg's own numbers",
                      abs(ymin - tmin) < 1.01 and abs(ymax - tmax) < 1.01 and abs(yavg - tavg) < 1.01,
                      f"panel {ymin}/{yavg}/{ymax} vs ffmpeg {tmin}/{tavg}/{tmax}")

            # the waveform button draws ffmpeg's own waveform of the same clip
            page.click("text=Waveform")
            page.wait_for_selector("#wfInfo img", timeout=30000)
            page.wait_for_timeout(600)
            src_img = page.evaluate("document.querySelector('#wfInfo img').src")
            check("the waveform image is served", "/file?path=" in src_img, src_img[-60:])
            size = page.evaluate("()=>{const i=document.querySelector('#wfInfo img');return {w:i.naturalWidth,h:i.naturalHeight}}")
            check("the waveform image really loaded", size["w"] > 100 and size["h"] > 50, str(size))
            page.screenshot(path=str(shots / "m5_scopes_ui.png"))
            br.close()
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
