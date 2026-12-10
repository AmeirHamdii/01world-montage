"""Headless check of M4 motion: two keyframes placed by hand in the inspector, then a render that really moves.

Run:  python scripts/check_motion.py [--shots DIR]
"""
from __future__ import annotations

import argparse
import hashlib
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


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="motionshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="motioncheck-"))
    media = work / "clip.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=320x480:rate=24", "-t", "4", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(media)], check=True)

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
        mid = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(media)}}))
        v = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0, "t_in": 0, "t_out": 4, "mode": "overwrite"}}))

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = b.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(900)

            # select the clip with a real click
            box = page.evaluate("""(cid)=>{const el=document.querySelector(`.clip[data-cid="${cid}"]`);
                const b=el.getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2}}""", v)
            page.mouse.click(box["x"], box["y"])
            page.wait_for_timeout(400)

            # first keyframe at the head of the clip: scale 1
            def ruler_x(sec):
                """Put the playhead at `sec` with a real click on the ruler, re-measuring it and the zoom first."""
                rb = page.evaluate("""(sec)=>{const r=document.getElementById('ruler').getBoundingClientRect();
                    return {x:r.x,y:r.y+r.height/2,pps:pps,w:r.width}}""", sec)
                page.mouse.click(rb["x"] + rb["pps"] * sec, rb["y"])
                page.wait_for_timeout(300)
            ruler_x(0.0)
            page.wait_for_timeout(300)
            page.fill("#pKfS", "1")
            page.click("text=أضف كيفريم")
            page.wait_for_timeout(600)

            # second keyframe near the tail: scale 2
            ruler_x(3.5)
            page.fill("#pKfS", "2")
            page.click("text=أضف كيفريم")
            page.wait_for_timeout(700)

            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == v][0]
            pts = clip["kf"].get("scale", [])
            check("two clicks in the inspector leave two scale keyframes",
                  len(pts) == 2 and abs(pts[0][1] - 1.0) < 1e-6 and abs(pts[1][1] - 2.0) < 1e-6,
                  f"scale={pts}")
            check("the keyframes land where the playhead was",
                  len(pts) == 2 and pts[0][0] < 0.2 and 3.2 < pts[1][0] <= 4.0,
                  f"times={[p[0] for p in pts]}")
            check("x and y got a flat point at the same times", all(len(clip["kf"].get(k, [])) == 2 for k in ("x", "y")),
                  str({k: len(clip["kf"].get(k, [])) for k in ("x", "y")}))

            # a motion preset writes its own two keyframes, and can be cleared again like any other
            page.click("text=امسح الحركة")
            page.wait_for_timeout(600)
            page.select_option("#pMp", "push_in")
            page.click("text=طبّق الحركة")
            page.wait_for_timeout(700)
            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == v][0]
            pts = clip["kf"].get("scale", [])
            check("the preset writes two scale keyframes the user can still edit",
                  len(pts) == 2 and abs(pts[0][1] - 1.0) < 1e-6 and abs(pts[1][1] - 1.12) < 1e-6,
                  f"scale={pts}")
            page.screenshot(path=str(shots / "m4_kf_ui.png"))

            # the render: same document, frames early and late must differ
            r = post(base + "/api/timeline/render", {})
            job = r.get("job_id") or r.get("id")
            for _ in range(240):
                page.wait_for_timeout(500)
                st = get(base + f"/api/job/{job}")
                if st.get("status") in ("done", "error"):
                    break
            files = sorted(work.rglob("*.mp4"), key=lambda f: f.stat().st_mtime)
            src = files[-1] if files and files[-1] != media else None
            check("the render produced a file", src is not None and src.stat().st_size > 1000,
                  (src.name + f" {src.stat().st_size} B") if src else "no output")
            if src:
                frames = []
                for t in ("0.2", "3.4"):
                    p = work / f"f{t}.png"
                    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(src),
                                    "-frames:v", "1", str(p)], check=True)
                    frames.append(p)
                check("the early and the late frame are different pictures", md5(frames[0]) != md5(frames[1]),
                      f"{md5(frames[0])[:12]} vs {md5(frames[1])[:12]}")
                for f in frames:
                    Path(str(shots / f.name)).write_bytes(f.read_bytes())
            b.close()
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
