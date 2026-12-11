"""Headless check of the doubled-audio warning: put the same media on V1 and A1 and see the editor warn.

Also checks the warning goes away when the duplicate is removed, and that the sound is not doubled afterwards.
Run:  python scripts/check_audio_double_warning.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="dblshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="dbl-"))
    src = work / "a.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc2=size=540x960:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)

    port = socket.socket(); port.bind(("127.0.0.1", 0)); p_port = port.getsockname()[1]; port.close()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={p_port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{p_port}"
    try:
        for _ in range(80):
            try:
                get(base + "/api/timeline"); break
            except Exception:
                time.sleep(0.25)
        post(base + "/api/timeline/new", {"w": 540, "h": 960, "fps": 30})
        mid = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(src)}})["made"]["id"]
        v = post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 6.0}})["made"]
        st = get(base + "/api/timeline")
        check("one copy of the media raises no warning", st["doubles"] == [], str(st["doubles"]))

        a = post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "A1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 6.0}})["made"]
        st = get(base + "/api/timeline")
        check("the same media on a video and an audio track is flagged", len(st["doubles"]) == 1,
              json.dumps(st["doubles"], ensure_ascii=False)[:100])

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1300)
            page.evaluate("fetch('/api/timeline').then(r=>r.json()).then(s=>setState(s))")
            page.wait_for_timeout(600)
            shown = page.evaluate("getComputedStyle(document.getElementById('doubleWarn')).display")
            check("the editor shows the warning", shown != "none", shown)
            text = page.inner_text("#doubleText")
            check("the warning says the sound will be doubled", "يتضاعف" in text and "dB" in text, text[:70])
            page.evaluate("document.querySelector('#doubleWarn').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m8_double_audio_warning.png"))
            page.click("#doubleLink")
            page.wait_for_timeout(900)
            after = get(base + "/api/timeline")
            check("the fix removes the duplicate audio clip", len(after["doubles"]) == 0 and len(after["doc"]["clips"]) == 1,
                  f"{len(after['doc']['clips'])} clips")
            check("the picture clip is still there", any(c["id"] == v for c in after["doc"]["clips"]))
            check("the warning disappears", page.evaluate("getComputedStyle(document.getElementById('doubleWarn')).display") == "none")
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
