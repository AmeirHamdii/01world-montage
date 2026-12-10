"""Headless check of the M5 secondary correction: set from the inspector with real clicks, then a render.

Run:  python scripts/check_secondary.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="secshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="seccheck-"))
    from o1montage.common import ffmpeg
    from PIL import Image
    made = {}
    for name, col in (("blue", "0x3366AA"), ("red", "0xAA3333")):
        p = work / f"{name}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={col}:s=320x480:r=24", "-t", "2", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        made[name] = p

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
        m1 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(made["blue"])}}))
        m2 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(made["red"])}}))
        a = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": m1, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": m2, "start": 2, "t_in": 0, "t_out": 2, "mode": "overwrite"}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(900)

            box = page.evaluate("""(cid)=>{const el=document.querySelector(`.clip[data-cid="${cid}"]`);
                const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}""", a)
            page.mouse.click(box["x"], box["y"])
            page.wait_for_timeout(400)
            page.select_option("#pSec", "blues")
            page.fill("#pSecS", "-1")
            page.click("text=طبّق الثانوي")
            page.wait_for_timeout(800)

            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == a][0]
            sec = clip.get("secondary") or {}
            check("the inspector sets a secondary on the blues",
                  sec.get("band") == "blues" and abs(sec.get("saturation", 0) + 1) < 1e-6, str(sec))
            page.screenshot(path=str(shots / "m5_secondary_ui.png"))

            r = post(base + "/api/timeline/render", {})
            job = r.get("job_id") or r.get("id")
            for _ in range(240):
                page.wait_for_timeout(500)
                st = get(base + f"/api/job/{job}")
                if st.get("status") in ("done", "error"):
                    break
            files = sorted(work.rglob("*.mp4"), key=lambda f: f.stat().st_mtime)
            out = files[-1] if files else None
            check("the render produced a file", out is not None and out.stat().st_size > 1000,
                  (out.name + f" {out.stat().st_size} B") if out else "no output")

            def grab(t, name):
                p = work / name
                subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                                "-frames:v", "1", str(p)], check=True)
                return p, Image.open(p).convert("RGB")

            bp, bim = grab("1", "blue.png")
            rp, rim = grab("3", "red.png")
            blue = bim.getpixel((bim.width // 2, bim.height // 2))
            red = rim.getpixel((rim.width // 2, rim.height // 2))
            check("the blue clip lost its colour", abs(blue[0] - blue[2]) < 22 and abs(blue[0] - blue[1]) < 22, str(blue))
            check("the red clip was left alone", red[0] > 150 and red[1] < 80, str(red))
            Path(shots / "m5_secondary_blue.png").write_bytes(bp.read_bytes())
            Path(shots / "m5_secondary_red.png").write_bytes(rp.read_bytes())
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
