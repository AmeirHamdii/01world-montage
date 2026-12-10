"""Headless check of the M5 colour wheels: set from the inspector with real clicks, then a render that proves each channel.

Run:  python scripts/check_wheels.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="wheelshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="wheelcheck-"))
    from o1montage.common import ffmpeg
    from PIL import Image
    src = work / "grey.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=0x808080:s=320x480:r=24", "-t", "2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(src)], check=True)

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
            page.fill("#pWhLR", "0.12")
            page.fill("#pWhGB", "0.8")
            page.fill("#pWhMG", "1.5")
            page.click("text=طبّق العجلات")
            page.wait_for_timeout(800)

            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == cid][0]
            wh = clip.get("wheels") or {}
            check("the inspector writes a lift on the red channel",
                  abs(((wh.get("lift") or {}).get("r", 0)) - 0.12) < 1e-6, str(wh.get("lift")))
            check("and a gain on the blue channel",
                  abs(((wh.get("gain") or {}).get("b", 1)) - 0.8) < 1e-6, str(wh.get("gain")))
            check("and a gamma on the green channel",
                  abs(((wh.get("gamma") or {}).get("g", 1)) - 1.5) < 1e-6, str(wh.get("gamma")))
            page.screenshot(path=str(shots / "m5_wheels_ui.png"))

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

            p = work / "wheels.png"
            subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", "1", "-i", str(out),
                            "-frames:v", "1", str(p)], check=True)
            im = Image.open(p).convert("RGB")
            px = im.getpixel((im.width // 2, im.height // 2))
            check("the red channel came up with the lift", px[0] > 134, str(px))
            check("the blue channel went down with the gain", px[2] < 130, str(px))
            check("the green channel came up with the gamma", px[1] > px[0] - 5, str(px))
            Path(shots / "m5_wheels_frame.png").write_bytes(p.read_bytes())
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
