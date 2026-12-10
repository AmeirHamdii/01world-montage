"""Headless check of the audio mixer (M3) with real input: a clip fader, a track fader, and the before/after listen.

Run:  python scripts/check_audio_mixer.py [--shots DIR]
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
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.loads(r.read().decode())


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def made_id(st):
    m = st.get("made")
    return m["id"] if isinstance(m, dict) else m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="audioshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="audiocheck-"))
    media = work / "clip.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=320x480:rate=24", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(media)],
                   check=True)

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
        mid = made_id(post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(media)}}))
        v = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0, "t_in": 0, "t_out": 4, "mode": "overwrite"}}))
        a = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "A1", "media": mid, "start": 0, "t_in": 0, "t_out": 4, "mode": "overwrite"}}))
        post(base + "/api/timeline/op", {"op": "link", "args": {"cid": v, "other": a}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = b.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/timeline")
            page.wait_for_timeout(900)

            # the clip fader and fades through the inspector
            box = page.evaluate("""(cid)=>{const el=document.querySelector(`.clip[data-cid="${cid}"]`);
                const b=el.getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2}}""", v)
            page.mouse.click(box["x"], box["y"])
            page.fill("#pGain", "-12")
            page.fill("#pFi", "0.4")
            page.fill("#pFo", "0.4")
            page.click("#applyBtn")
            page.wait_for_timeout(800)
            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == v][0]
            check("the inspector sets level and fades on the clip",
                  clip["gain"] == -12 and abs(clip["fade_in"] - 0.4) < 1e-6 and abs(clip["fade_out"] - 0.4) < 1e-6,
                  f"gain={clip['gain']}, fades={clip['fade_in']}/{clip['fade_out']}")

            # tone control and the noise reducer through the same inspector
            page.fill("#pEqL", "8")
            page.fill("#pEqM", "-4")
            page.check("#pDn")
            page.click("#applyBtn")
            page.wait_for_timeout(800)
            doc = get(base + "/api/timeline")["doc"]
            clip = [c for c in doc["clips"] if c["id"] == v][0]
            check("the inspector sets the three EQ bands and the noise reducer",
                  clip["eq"] == {"low": 8.0, "mid": -4.0, "high": 0.0} and clip["denoise"] is True,
                  f"eq={clip['eq']}, denoise={clip['denoise']}")

            # the track fader in the mixer, driven with the keyboard
            fader = page.locator("#mixRows .mx").nth(1).locator("input[type=range]")
            fader.focus()
            for _ in range(8):
                page.keyboard.press("ArrowRight")   # the page is right-to-left, so this lowers the fader
            page.wait_for_timeout(900)
            doc = get(base + "/api/timeline")["doc"]
            track = [t for t in doc["tracks"] if t["id"] == "A1"][0]
            check("the mixer fader moves the track level", track["gain"] <= -3.5, f"A1 gain={track['gain']} dB")

            # ducking: the voice track and a music track that gives way
            a2 = made_id(post(base + "/api/timeline/op", {"op": "add_track", "args": {"kind": "audio"}}))
            post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": a2, "media": mid, "start": 0, "t_in": 0, "t_out": 4, "mode": "overwrite"}})
            page.evaluate("api('/api/timeline').then(s=>setState(s))")
            page.wait_for_timeout(700)
            rows = page.locator("#mixRows .mx")
            rows.nth(1).locator(".mx2 select").first.select_option("voice")
            page.wait_for_timeout(600)
            rows.nth(2).locator(".mx2 select").first.select_option("music")
            page.wait_for_timeout(400)
            page.locator("#mixRows .mx").nth(2).locator(".mx2 select").nth(1).select_option("-12")
            page.wait_for_timeout(800)
            doc = get(base + "/api/timeline")["doc"]
            tr = {t["id"]: t for t in doc["tracks"]}
            check("the mixer sets the voice and the ducked music track",
                  tr["A1"]["role"] == "voice" and tr[a2]["role"] == "music" and abs(tr[a2]["duck"] + 12) < 1e-6,
                  f"A1={tr['A1']['role']}, {a2}={tr[a2]['role']} duck={tr[a2]['duck']}")

            # the delivery gate
            page.click("#dlvBtn")
            page.wait_for_timeout(100)
            txt = ""
            for _ in range(60):
                page.wait_for_timeout(500)
                txt = page.inner_text("#dlvInfo")
                if "LUFS" in txt: break
            check("the delivery check reports a loudness inside the window", "LUFS" in txt, txt.strip())

            # the before/after listen
            page.click("#abBtn")
            page.wait_for_selector("#abAudio[src]", timeout=30000)
            src = page.evaluate("document.getElementById('abAudio').src")
            check("before/after renders a listen of the selected clip", "/file?path=" in src, src.split("/file?path=")[-1][:60])
            page.evaluate("const b=document.querySelector('#insp .body'); if(b) b.scrollTop=0;")
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "m3_mixer.png"))
            b.close()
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
