"""Render one timeline twice, once as the project and once at K4, and read the files back.

Checks the real files, not the request: ffmpeg's own report of the size, and the pixels of a frame.
Run:  python scripts/check_k4_export.py [--shots DIR]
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="k4shots-"))
    shots.mkdir(parents=True, exist_ok=True)

    from o1montage import timeline as T, timeline_render as R, export_settings as ES
    from o1montage.common import ffmpeg
    from PIL import Image

    work = Path(tempfile.mkdtemp(prefix="k4-"))
    src = work / "src.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=1080x1920:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "1.2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)

    d = T.new(1080, 1920, 30)
    mid = T.add_media(d, str(src), "video", 1.2)
    T.add_clip(d, "V1", mid, 0.0, 0.0, 1.2)
    T.add_clip(d, "A1", mid, 0.0, 0.0, 1.2)

    nat = ES.resolve(d, "native")
    k4 = ES.resolve(d, "k4")
    check("the K4 preset keeps the project's vertical shape", (k4["w"], k4["h"]) == (2160, 3840), f"{k4['w']}x{k4['h']}")
    check("a 1080-wide source is flagged as smaller than K4", k4["sources_below"] >= 1 and k4["enlarged"] is True, str(k4["sources_below"]))

    t0 = time.time()
    p_nat = R.render(ES.doc_for(d, nat), work / "native.mp4")
    p_k4 = R.render(ES.doc_for(d, k4), work / "k4.mp4")
    secs = round(time.time() - t0, 1)
    n, k = ES.probe(p_nat), ES.probe(p_k4)
    check("the plain export is still the project size", (n["w"], n["h"]) == (1080, 1920), f"{n['w']}x{n['h']}")
    check("the K4 export is really 2160x3840", (k["w"], k["h"]) == (2160, 3840), f"{k['w']}x{k['h']} in {secs}s")
    check("the project itself was not resized", (d["settings"]["w"], d["settings"]["h"]) == (1080, 1920))

    frame = work / "k4-frame.png"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", "0.6", "-i", str(p_k4),
                    "-frames:v", "1", str(frame)], check=True)
    im = Image.open(frame).convert("RGB")
    px = list(im.resize((64, 64)).getdata())
    lum = sum(sum(p) / 3 for p in px) / len(px)
    colours = len({p for p in px})
    check("the K4 frame is a real picture, not black", 10 < lum < 245 and colours > 40, f"lum {lum:.0f}, {colours} colours, {im.size}")

    port = socket.socket(); port.bind(("127.0.0.1", 0)); p_port = port.getsockname()[1]; port.close()
    srv = subprocess.Popen([sys.executable, "-c", f"from o1montage import webui; webui.serve(port={p_port}, open_browser=False)"],
                           env={**os.environ, "O1M_WORK": str(work)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        base = f"http://127.0.0.1:{p_port}"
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
            page.wait_for_timeout(900)
            page.select_option("#qPreset", "k4")
            page.fill("#qName", "نسخة K4")
            page.click("#qAdd")
            page.wait_for_timeout(700)
            api = json.loads(page.evaluate("fetch('/api/queue').then(r=>r.text())"))
            st = (api["jobs"] or [{}])[0].get("settings") or {}
            check("a job added as K4 carries 2160x3840", (st.get("w"), st.get("h")) == (2160, 3840), f"{st.get('w')}x{st.get('h')}")
            check("the queue row marks it K4", "K4" in page.inner_text("#qList"))
            page.evaluate("document.querySelector('#qList').scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "_panel.png"))
            br.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()

    panel = Image.open(shots / "_panel.png").convert("RGB")
    ph = 420
    fw = int(im.width * ph / im.height)
    combo = Image.new("RGB", (fw + 12 + panel.width * ph // panel.height, ph), (14, 58, 67))
    combo.paste(im.resize((fw, ph)), (0, 0))
    combo.paste(panel.resize((panel.width * ph // panel.height, ph)), (fw + 12, 0))
    combo.save(shots / "m6_k4_export.png")
    print(f"shots: {shots}")
    print("RESULT " + ("OK" if not FAILS else "FAILED: " + ", ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
