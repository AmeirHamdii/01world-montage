"""Headless check of the ask-the-agent panel: type a request, press the button, then read the timeline back.

The point is that the result is an editable timeline in the editor, not a rendered file.
Run:  python scripts/check_agent_build.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="askshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="ask-"))
    from o1montage.common import ffmpeg
    for name, colour in (("a.mp4", "red"), ("b.mp4", "blue")):
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={colour}:s=540x960:r=30", "-t", "8", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(work / name)], check=True)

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
        for name in ("a.mp4", "b.mp4"):
            post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(work / name)}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1100)
            page.fill("#askText", "اعمل ريل ١٠ ثواني من الميديا اللي في المشروع")
            page.click("#askGo")
            page.wait_for_timeout(1500)
            out = page.inner_text("#askOut")
            check("the panel reports what it built", "مقطع" in out and "ثانية" in out, out.replace("\n", " | ")[:80])
            state = get(base + "/api/timeline")
            doc = state["doc"]
            check("the editor now holds a timeline, not a video", len(doc["clips"]) == 2, f"{len(doc['clips'])} clips")
            check("the clips are in the order the request asked for", [c["start"] for c in doc["clips"]] == sorted(c["start"] for c in doc["clips"]))
            check("the result is a vertical reel", (doc["settings"]["w"], doc["settings"]["h"]) == (1080, 1920),
                  f"{doc['settings']['w']}x{doc['settings']['h']}")
            check("the length is close to the ten seconds asked for", 8.5 <= state["duration"] <= 10.6, f"{state['duration']}s")
            check("it can be undone like any edit", state["can_undo"] is True)
            check("a dissolve joins the two clips", any(c.get("xfade") for c in doc["clips"]))
            # a second request that names one file only
            page.fill("#askText", "اعمل ريل ٦ ثواني من b.mp4 بس")
            page.click("#askGo")
            page.wait_for_timeout(1200)
            state2 = get(base + "/api/timeline")
            names = [m for m in state2["doc"]["media"].values()]
            check("naming one file keeps only that file", len(state2["doc"]["clips"]) == 1,
                  f"{len(state2['doc']['clips'])} clips, media {len(names)}")
            check("the named cut is the one asked for", abs(state2["duration"] - 6.0) <= 0.4, f"{state2['duration']}s")
            page.evaluate("document.querySelector('#askOut').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m7_agent_build.png"))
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
