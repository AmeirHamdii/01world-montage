"""Headless check of M4 transitions: a dissolve set from the inspector, then a render that really mixes the two clips.

Run:  python scripts/check_transitions.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="xfshtos-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="xfcheck-"))
    from o1montage.common import ffmpeg
    from PIL import Image
    media = {}
    for name, col in (("red", "red"), ("blue", "blue")):
        p = work / f"{name}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={col}:s=320x480:r=24", "-t", "3", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        media[name] = p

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
        m1 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(media["red"])}}))
        m2 = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(media["blue"])}}))
        a = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": m1, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))
        b = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": m2, "start": 2, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))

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
            page.select_option("#pXf", "dissolve")
            page.fill("#pXfD", "0.5")
            page.click("text=طبّق الانتقال")
            page.wait_for_timeout(800)

            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == a][0]
            check("the inspector puts a dissolve on the clip",
                  (clip.get("xfade") or {}).get("type") == "dissolve" and abs((clip.get("xfade") or {}).get("dur", 0) - 0.5) < 1e-6,
                  str(clip.get("xfade")))
            check("the dissolve points at the clip right after it",
                  (doc["clips"][0]["id"] == a and doc["clips"][1]["id"] == b), f"{a} -> {b}")
            page.screenshot(path=str(shots / "m4_xf_ui.png"))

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

            def avg(t):
                p = work / f"x{t}.png"
                subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(src),
                                "-frames:v", "1", str(p)], check=True)
                im = Image.open(p).convert("RGB")
                row = [im.getpixel((x, im.height // 2)) for x in range(0, im.width, 8)]
                return tuple(sum(c[i] for c in row) // len(row) for i in range(3)), p

            early, _ = avg("1.9")
            mid, midp = avg("2.25")
            late, latep = avg("2.6")
            check("before the cut the picture is the first clip", early[0] > 200 and early[2] < 60, str(early))
            check("after the dissolve the picture is the second clip", late[2] > 200 and late[0] < 60, str(late))
            check("in the middle of the dissolve the two clips are mixed",
                  40 < mid[0] < 220 and 40 < mid[2] < 220, str(mid))
            for p in (midp, latep):
                Path(shots / p.name).write_bytes(p.read_bytes())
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
