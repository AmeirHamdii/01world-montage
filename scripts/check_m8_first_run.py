"""M8 first slice: the shortcut, the first-run welcome, and how long things actually take.

Measures from outside: time to start the editor and answer the first request, time to open a 60-clip project,
and time to render ten seconds of 1080x1920. Saves the welcome screen as a picture.
Run:  python scripts/check_m8_first_run.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="m8shots-"))
    shots.mkdir(parents=True, exist_ok=True)

    from o1montage import launcher as L, timeline as T
    from o1montage.common import ffmpeg

    # 1. the shortcut
    made = L.all_for_this_platform(shots / "shortcuts")
    check("a shortcut file is written for this platform", len(made) == 1 and made[0].is_file(), made[0].name)
    body = made[0].read_text(encoding="utf-8")
    check("the shortcut opens the editor, not a terminal command", "-m o1montage ui" in body and "Terminal=false" in body)

    work = Path(tempfile.mkdtemp(prefix="m8-"))
    src = work / "a.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc2=size=1080x1920:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "12", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)

    # 2. startup time, measured from the outside
    port = socket.socket(); port.bind(("127.0.0.1", 0)); p_port = port.getsockname()[1]; port.close()
    t0 = time.time()
    srv = subprocess.Popen([sys.executable, "-m", "o1montage", "ui", "--no-open", "--port", str(p_port)],
                           env={**os.environ, "O1M_WORK": str(work)}, cwd=str(ROOT),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{p_port}"
    try:
        for _ in range(200):
            try:
                get(base + "/api/timeline"); break
            except Exception:
                time.sleep(0.1)
        startup = round((time.time() - t0) * 1000)
        check("the editor answers within a few seconds of launch", startup < 8000, f"{startup} ms")

        # 3. opening a 60-clip project
        d = T.new(1080, 1920, 30)
        m = T.add_media(d, str(src), "video", 12.0)
        for i in range(60):
            T.add_clip(d, "V1", m, i * 0.2, 0.0, 0.2)
        t1 = time.time()
        T.save("sixty", d, work)
        saved = round((time.time() - t1) * 1000)
        t2 = time.time()
        again = T.load("sixty", work)
        opened = round((time.time() - t2) * 1000)
        check("a 60-clip project saves and reopens quickly", saved < 2000 and opened < 2000,
              f"save {saved} ms, open {opened} ms, {len(again['clips'])} clips")

        # 4. rendering ten seconds
        post(base + "/api/timeline/new", {"w": 1080, "h": 1920, "fps": 30})
        mid = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(src)}})["made"]["id"]
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 10.0}})
        t3 = time.time()
        job = post(base + "/api/timeline/render", {})
        jid = job.get("job_id") or job.get("id")
        while True:
            st = get(base + f"/api/job/{jid}")
            if st.get("status") in ("done", "error"):
                break
            time.sleep(0.3)
        render_s = round(time.time() - t3, 1)
        check("ten seconds of 1080x1920 renders without error", st.get("status") == "done", st.get("error") or f"{render_s}s")
        check("the render keeps up with real time or better", render_s < 30, f"{render_s}s for 10s of video")

        # 5. the first-run welcome, and that it does not come back
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1400)
            shown = page.evaluate("getComputedStyle(document.getElementById('welcome')).display")
            check("the first run shows the welcome", shown != "none", shown)
            text = page.inner_text("#welcome")
            check("the welcome says what to do in three steps", "١)" in text and "٣)" in text)
            pos = page.evaluate("()=>{const s=getComputedStyle(document.getElementById('welcome'));return {p:s.position,z:s.zIndex}}")
            check("the welcome sits over the editor, not inside the side panel", pos["p"] == "fixed" and int(pos["z"] or 0) > 100, str(pos))
            inside = page.evaluate("()=>!!document.querySelector('#inspector #welcome, .side #welcome')")
            check("no welcome block is left in the inspector", inside is False)
            page.wait_for_timeout(200)
            page.screenshot(path=str(shots / "m8_first_run.png"))
            page.click("#welcomeGo")
            page.wait_for_timeout(600)
            check("pressing start closes it", page.evaluate("getComputedStyle(document.getElementById('welcome')).display") == "none")
            page.reload()
            page.wait_for_timeout(1400)
            check("it does not come back on the next visit",
                  page.evaluate("getComputedStyle(document.getElementById('welcome')).display") == "none")
            br.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()

    print("\n| القياس | الرقم |")
    print("|---|---|")
    print(f"| فتح المحرر لحد أول رد | {startup} ms |")
    print(f"| حفظ مشروع ٦٠ مقطع | {saved} ms |")
    print(f"| فتح نفس المشروع | {opened} ms |")
    print(f"| رندر ١٠ ثواني 1080x1920 | {render_s} ثانية |")
    print(f"shots: {shots}")
    print("RESULT " + ("OK" if not FAILS else "FAILED: " + ", ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
