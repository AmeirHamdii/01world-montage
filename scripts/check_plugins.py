"""Headless check of the plugins panel: a plugin file on disk, then a real click that runs it.

Run:  python scripts/check_plugins.py [--shots DIR]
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


PLUGIN = '''NAME = "علامات كل ٥ ثواني"
DESCRIPTION = "يحط علامة كل ٥ ثواني على التايم لاين"


def apply(doc):
    total = max(c["start"] + (c["out"] - c["in"]) / c.get("speed", 1.0) for c in doc["clips"]) if doc["clips"] else 0
    t = 5.0
    while t < total:
        doc["markers"].append({"t": round(t, 2), "label": "٥ ث", "color": "mint"})
        t += 5.0
    return doc
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="plugshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="plug-"))
    (work / "plugins").mkdir()
    (work / "plugins" / "marks.py").write_text(PLUGIN, encoding="utf-8")
    from o1montage.common import ffmpeg
    src = work / "a.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=teal:s=540x960:r=30", "-t", "18", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)

    port = socket.socket(); port.bind(("127.0.0.1", 0)); p_port = port.getsockname()[1]; port.close()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={p_port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{p_port}"
    try:
        for _ in range(80):
            try:
                get(base + "/api/plugins"); break
            except Exception:
                time.sleep(0.25)
        post(base + "/api/timeline/new", {"w": 540, "h": 960, "fps": 30})
        mid = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(src)}})["made"]["id"]
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 18.0}})

        listed = get(base + "/api/plugins")["plugins"]
        check("the plugin file on disk is listed", len(listed) == 1 and listed[0]["name"] == "علامات كل ٥ ثواني", str(listed))

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1100)
            check("the panel shows the plugin's own name", "علامات" in page.inner_text("#plugList"))
            page.click("#plugList button")
            page.wait_for_timeout(1200)
            state = get(base + "/api/timeline")
            marks = state["doc"]["markers"]
            check("running it put markers on the timeline", len(marks) == 3, str([m["t"] for m in marks]))
            check("the markers sit where the plugin said", [m["t"] for m in marks] == [5.0, 10.0, 15.0])
            check("the run is an undo step", state["can_undo"] is True)
            page.evaluate("document.querySelector('#plugList').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m7_plugins.png"))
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
