"""Headless check of the timeline page with real mouse and keyboard input (M1).

Starts the editor on a spare port with a temporary work folder, opens `/timeline` in Chrome through
Playwright and drives the page the way a person does: drag a clip along its track, drag a clip down
to a second video track, split at the playhead, undo. Each step is checked against the server's own
document, not against the page's own idea of it.

Run:  python scripts/check_timeline_page.py [--shots DIR]
Needs: playwright (pip install playwright) and a local Chrome.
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
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def get(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.loads(r.read().decode())


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def sample_clip(path):
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "testsrc=size=320x480:rate=24",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)],
                   check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="tlshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="tlcheck-"))
    media = work / "sample.mp4"
    sample_clip(media)

    port = free_port()
    env = {**os.environ, "O1M_WORK": str(work)}
    srv = subprocess.Popen([sys.executable, "-c",
                            f"from o1montage import webui; webui.serve(port={port}, open_browser=False)"],
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                get(base + "/api/timeline")
                break
            except Exception:
                time.sleep(0.25)
        else:
            raise RuntimeError("editor server did not start")

        post(base + "/api/timeline/new", {"w": 1080, "h": 1920, "fps": 24})
        mid = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(media)}})["made"]["id"]
        cid = post(base + "/api/timeline/op",
                   {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0, "t_in": 0, "t_out": 1.5}})["made"]
        post(base + "/api/timeline/op", {"op": "add_track", "args": {"kind": "video"}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(base + "/timeline")
            page.wait_for_selector(".clip", timeout=15000)
            page.wait_for_timeout(600)          # let the strip / waveform requests land

            st = get(base + "/api/timeline")
            check("the page draws the clip", page.locator(".clip").count() == 1)
            bg = page.evaluate("getComputedStyle(document.querySelector('.clip .art')).backgroundImage")
            check("the clip carries a filmstrip", "/api/timeline/thumb" in bg, bg[:60])
            pps = page.evaluate("pps")

            # 1. drag the clip along its own track
            box = page.locator(".clip").first.bounding_box()
            x0, y0 = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(x0, y0)
            page.mouse.down()
            page.mouse.move(x0 + 120, y0, steps=12)
            page.mouse.up()
            page.wait_for_timeout(500)
            st = get(base + "/api/timeline")
            start = st["doc"]["clips"][0]["start"]
            check("dragging the mouse moves the clip", abs(start - 120 / pps) < 0.2, f"start={start:.2f}s, 120px={120 / pps:.2f}s")

            # 2. drag the clip down to the second video track
            lane = page.locator('.lane[data-track="V2"]').bounding_box()
            box = page.locator(".clip").first.bounding_box()
            x1, y1 = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(x1, y1)
            page.mouse.down()
            page.mouse.move(x1, lane["y"] + lane["height"] / 2, steps=12)
            page.mouse.up()
            page.wait_for_timeout(500)
            st = get(base + "/api/timeline")
            check("dragging the clip to another track moves it there",
                  st["doc"]["clips"][0]["track"] == "V2", st["doc"]["clips"][0]["track"])

            # 3. split at the playhead with the real S key, then undo with Ctrl+Z
            c = st["doc"]["clips"][0]
            page.mouse.click(box["x"] + 6, box["y"] + box["height"] / 2)   # select
            ruler = page.locator("#ruler").bounding_box()
            clip_mid = c["start"] + 0.7
            page.mouse.click(ruler["x"] + clip_mid * pps, ruler["y"] + ruler["height"] / 2)
            page.keyboard.press("s")
            page.wait_for_timeout(500)
            st = get(base + "/api/timeline")
            check("the S key splits at the playhead", len(st["doc"]["clips"]) == 2, f"{len(st['doc']['clips'])} clips")
            page.keyboard.press("Control+z")
            page.wait_for_timeout(500)
            st = get(base + "/api/timeline")
            check("Ctrl+Z undoes the split", len(st["doc"]["clips"]) == 1, f"{len(st['doc']['clips'])} clips")

            page.screenshot(path=str(shots / "timeline_page.png"))
            browser.close()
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
