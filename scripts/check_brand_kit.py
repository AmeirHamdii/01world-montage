"""Headless check of the brand kit panel: save a look from one clip and put it on another, with real clicks.

Reads the result back from the server's own document, so it checks the project, not the button.
Run:  python scripts/check_brand_kit.py [--shots DIR]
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
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="brandshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="brand-"))
    src = work / "src.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=540x960:rate=30", "-t", "4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)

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

        st = post(base + "/api/timeline/new", {"w": 540, "h": 960, "fps": 30})
        mid = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(src)}})["made"]["id"]
        a = post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0.0, "t_in": 0.0, "t_out": 2.0}})["made"]
        b = post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 2.0, "t_in": 2.0, "t_out": 4.0}})["made"]
        post(base + "/api/timeline/op", {"op": "set_grade", "args": {"cid": a, "contrast": 1.4, "warmth": 0.3}})
        post(base + "/api/timeline/op", {"op": "set_transfer", "args": {"cid": a, "kind": "slog3"}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1100)

            sw = page.eval_on_selector_all("#brandSw span", "els => els.map(e => getComputedStyle(e).backgroundColor)")
            check("the four brand colours are drawn", len(sw) == 4 and "rgb(255, 138, 112)" in sw, str(sw))

            page.evaluate(f"sel='{a}';updatePreview&&updatePreview()")
            page.fill("#lookName", "دافئ 01")
            page.click("#lookSave")
            page.wait_for_timeout(800)
            looks = get(base + "/api/brand")["kits"]["01 World"]["looks"]
            check("saving a look stores it under the brand kit", "دافئ 01" in looks, str(list(looks)))
            check("the stored look carries the grade and the transfer",
                  looks["دافئ 01"]["look"].get("grade", {}).get("contrast") == 1.4 and looks["دافئ 01"]["look"].get("transfer") == "slog3",
                  json.dumps(looks["دافئ 01"]["look"], ensure_ascii=False)[:120])

            page.evaluate(f"sel='{b}'")
            page.click("#lookList button")
            page.wait_for_timeout(900)
            doc = get(base + "/api/timeline")
            clips = {c["id"]: c for c in doc["doc"]["clips"]}
            cb = clips[b]
            check("applying it puts the same grade on the other clip",
                  (cb.get("grade") or {}).get("contrast") == 1.4 and cb.get("transfer") == "slog3", json.dumps(cb.get("grade"), ensure_ascii=False))
            check("the other clip did not move", abs(cb["start"] - 2.0) < 1e-6, str(cb["start"]))

            page.evaluate("document.querySelector('#lookList').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m6_brand_kit.png"))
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
