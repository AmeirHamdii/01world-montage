"""Headless check of the export queue panel: add jobs with the button, read them back, clear them.

Run:  python scripts/check_export_queue.py [--shots DIR]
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="qshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="qcheck-"))
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/api/queue", timeout=30).read(); break
            except Exception:
                time.sleep(0.25)

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1000)

            check("the queue starts empty", "الطابور فاضي" in page.inner_text("#qList"))

            page.fill("#qName", "نسخة الريلز")
            page.click("#qAdd")
            page.wait_for_timeout(600)
            page.fill("#qName", "نسخة الفيد")
            page.click("#qAdd")
            page.wait_for_timeout(600)
            rows = page.eval_on_selector_all("#qList div", "els => els.filter(e => e.textContent.includes('في الانتظار')).length")
            check("two presses of the button queue two jobs", rows == 2, f"{rows} waiting")
            names = page.inner_text("#qList")
            check("the names typed show in the queue", "نسخة الريلز" in names and "نسخة الفيد" in names)

            api = json.loads(page.evaluate("fetch('/api/queue').then(r=>r.text())"))
            check("the server holds the same two jobs", len(api["jobs"]) == 2 and api["jobs"][1]["name"] == "نسخة الفيد",
                  str([j["name"] for j in api["jobs"]]))

            page.evaluate("document.querySelector('#qList').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m6_export_queue.png"))

            page.click("#qClear")
            page.wait_for_timeout(600)
            check("مسح empties the queue", "الطابور فاضي" in page.inner_text("#qList"))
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
