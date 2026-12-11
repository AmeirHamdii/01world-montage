"""Headless check of the optional translation: the size is shown, nothing downloads before a yes, then it is ready.

The engine is stubbed (O1M_TRANSLATE_FAKE=1) so this proves the flow without pulling a 200 MB model; the real
download is the same code path with the stub removed.
Run:  python scripts/check_translation.py [--shots DIR]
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
    shots = Path(args.shots or tempfile.mkdtemp(prefix="trshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="tr-"))
    port = socket.socket(); port.bind(("127.0.0.1", 0)); p_port = port.getsockname()[1]; port.close()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={p_port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work), "O1M_TRANSLATE_FAKE": "1"},
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{p_port}"
    try:
        for _ in range(80):
            try:
                get(base + "/api/translate"); break
            except Exception:
                time.sleep(0.25)

        s0 = get(base + "/api/translate")
        check("nothing is ready before the user asks", s0["model"] is False and s0["downloading"] is False)
        check("the size is known before any download", s0["size"]["bytes"] > 100_000_000 and "ميجا" in s0["size"]["label"],
              str(s0["size"]["label"]))

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = br.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(1100)
            check("the panel shows the download size", "ميجا" in page.inner_text("#trStatus"), page.inner_text("#trStatus"))
            page.click("#trAsk")
            page.wait_for_timeout(500)
            conf = page.inner_text("#trConfirm")
            check("it asks before downloading, and repeats the size", "تحب أنزّل" in conf and "ميجا" in conf, conf.replace("\n", " ")[:70])
            still = get(base + "/api/translate")
            check("no download started just from opening the question", still["downloading"] is False and still["model"] is False)
            page.evaluate("document.querySelector('#trStatus').scrollIntoView({block:'center'})")
            page.wait_for_timeout(200)
            page.screenshot(path=str(shots / "m7_translation_confirm.png"))

            page.click("#trGo")
            page.wait_for_timeout(2500)
            s1 = get(base + "/api/translate")
            check("after the yes the download ran and the model is ready", s1["model"] is True and s1["downloading"] is False,
                  f"done={s1['done']} stage={s1['stage']}")
            check("the panel says it is ready offline", "أوفلاين" in page.inner_text("#trStatus"), page.inner_text("#trStatus"))
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m7_translation_ready.png"))
            br.close()

        out = post(base + "/api/translate/try", {"lines": ["إزيك يا أمير", "النهاردة يوم جديد"]})
        check("it translates line by line once ready", len(out["lines"]) == 2 and all(out["lines"]), str(out["lines"])[:80])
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
