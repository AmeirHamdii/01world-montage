"""Headless check of the first colour slice: a grade set from the inspector with real clicks, then a brighter render.

Run:  python scripts/check_grade.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="gradeshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="gradecheck-"))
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
            page.fill("#pGrB", "0.25")
            page.fill("#pGrC", "1.1")
            page.fill("#pGrS", "1.2")
            page.fill("#pGrW", "0.3")
            page.click("text=طبّق التصحيح")
            page.wait_for_timeout(800)

            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == cid][0]
            g = clip.get("grade") or {}
            check("the inspector writes the four grade controls",
                  abs(g.get("brightness", 0) - 0.25) < 1e-6 and abs(g.get("contrast", 1) - 1.1) < 1e-6
                  and abs(g.get("saturation", 1) - 1.2) < 1e-6 and abs(g.get("warmth", 0) - 0.3) < 1e-6, str(g))
            page.screenshot(path=str(shots / "m5_grade_ui.png"))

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

            p = work / "graded.png"
            subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", "1", "-i", str(out),
                            "-frames:v", "1", str(p)], check=True)
            im = Image.open(p).convert("RGB")
            px = im.getpixel((im.width // 2, im.height // 2))
            check("the grey frame came out brighter than 128", px[0] > 165, str(px))
            check("the warmth pushed red above blue", px[0] > px[2] + 8, str(px))
            Path(shots / "m5_grade_frame.png").write_bytes(p.read_bytes())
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
