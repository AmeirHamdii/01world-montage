"""Headless check of the M6 safe-area guides: toggle them on, switch platform, and read the boxes off the page.

Run:  python scripts/check_safe_areas.py [--shots DIR]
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="safeshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="safecheck-"))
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

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(900)

            check("the guides start hidden", page.evaluate("getComputedStyle(document.getElementById('safeWrap')).display") == "none")
            page.click("#safeBtn")
            page.wait_for_timeout(400)
            boxes = page.evaluate("document.querySelectorAll('#safeWrap div div').length")
            check("pressing the button draws the guide boxes", boxes >= 3, f"{boxes} boxes")
            reels = page.evaluate("()=>{const b=document.querySelectorAll('#safeWrap div div')[1].getBoundingClientRect();const f=document.querySelectorAll('#safeWrap div div')[0].getBoundingClientRect();return {insetTop:Math.round((b.top-f.top)/f.height*100),insetSide:Math.round((f.right-b.right)/f.width*100)}}")
            check("the reels guides leave 10% top and 6% sides", reels["insetTop"] == 10 and reels["insetSide"] == 6, str(reels))
            page.select_option("#safePlat", "yt")
            page.wait_for_timeout(400)
            yt = page.evaluate("()=>{const b=document.querySelectorAll('#safeWrap div div')[1].getBoundingClientRect();const f=document.querySelectorAll('#safeWrap div div')[0].getBoundingClientRect();return {insetTop:Math.round((b.top-f.top)/f.height*100),insetSide:Math.round((f.right-b.right)/f.width*100)}}")
            check("switching to youtube leaves 5% all round", yt["insetTop"] == 5 and yt["insetSide"] == 5, str(yt))
            page.evaluate("document.getElementById('safeWrap').scrollIntoView({block:'center'})")
            page.wait_for_timeout(400)
            page.screenshot(path=str(shots / "m6_safe_areas.png"))
            page.click("#safeBtn")
            page.wait_for_timeout(300)
            check("pressing again hides them", page.evaluate("getComputedStyle(document.getElementById('safeWrap')).display") == "none")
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
