"""Headless check of M4 masks: a shape set from the inspector with real clicks, then a render that shows it.

Run:  python scripts/check_masks.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="maskshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="maskcheck-"))
    from o1montage.common import ffmpeg
    from PIL import Image
    bg = work / "bg.mp4"
    fg = work / "fg.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=0x0000FF:s=320x480:rate=24", "-t", "2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(bg)], check=True)
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=0xFF0000:s=320x480:rate=24", "-t", "2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(fg)], check=True)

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
        m1 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(bg)}}))
        m2 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(fg)}}))
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": m1, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}})
        v2 = made_id(post(base + "/api/timeline/op", {"op": "add_track", "args": {"kind": "video"}}))
        top = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": v2, "media": m2, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(900)

            box = page.evaluate("""(cid)=>{const el=document.querySelector(`.clip[data-cid="${cid}"]`);
                const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}""", top)
            page.mouse.click(box["x"], box["y"])
            page.wait_for_timeout(400)
            page.select_option("#pMk", "circle")
            page.fill("#pMkF", "0.02")
            page.click("text=طبّق القناع")
            page.wait_for_timeout(800)

            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == top][0]
            mk = clip.get("mask") or {}
            check("the inspector puts a circle mask on the clip",
                  mk.get("shape") == "circle" and abs(mk.get("feather", 0) - 0.02) < 1e-6 and not mk.get("invert"),
                  str(mk))
            page.screenshot(path=str(shots / "m4_mask_ui.png"))

            r = post(base + "/api/timeline/render", {})
            job = r.get("job_id") or r.get("id")
            for _ in range(240):
                page.wait_for_timeout(500)
                st = get(base + f"/api/job/{job}")
                if st.get("status") in ("done", "error"):
                    break
            files = sorted(work.rglob("*.mp4"), key=lambda f: f.stat().st_mtime)
            src = files[-1] if files else None
            check("the render produced a file", src is not None and src.stat().st_size > 1000,
                  (src.name + f" {src.stat().st_size} B") if src else "no output")

            p = work / "masked.png"
            subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", "1", "-i", str(src),
                            "-frames:v", "1", str(p)], check=True)
            im = Image.open(p).convert("RGB")
            w, h = im.size
            middle = im.getpixel((w // 2, h // 2))      # inside the shape
            outside = im.getpixel((int(w * 0.05), int(h * 0.25)))   # beside the shape, where the track below has to show
            check("the middle of the frame is the masked clip", middle[0] > 180 and middle[1] < 90, str(middle))
            check("the track below shows beside the shape", outside[2] > 180 and outside[0] < 60, str(outside))
            Path(shots / "m4_mask_frame.png").write_bytes(p.read_bytes())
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
