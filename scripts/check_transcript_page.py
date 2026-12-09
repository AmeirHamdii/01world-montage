"""Headless check of the transcript editor (M2) with real clicks.

Starts the editor on a spare port with a temporary work folder, writes a small Arabic words file next
to a 4 s test clip, opens `/timeline`, opens the transcript drawer, loads the words, removes one word,
applies it, and checks that the timeline's cuts and the reviewed SRT follow the words.

Run:  python scripts/check_transcript_page.py [--shots DIR]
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

WORDS = [
    {"w": "في", "start": 0.00, "end": 0.30, "conf": 0.93},
    {"w": "سورة", "start": 0.32, "end": 0.70, "conf": 0.90},
    {"w": "الكهف", "start": 0.72, "end": 1.20, "conf": 0.38},
    {"w": "قصّة", "start": 1.60, "end": 1.95, "conf": 0.91},
    {"w": "فتية", "start": 1.97, "end": 2.40, "conf": 0.80},
    {"w": "آمنوا", "start": 2.42, "end": 2.90, "conf": 0.86},
]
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="trshots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="trcheck-"))
    media = work / "clip.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=320x480:rate=24", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(media)],
                   check=True)
    words = work / "clip.review.words.json"
    words.write_text(json.dumps(WORDS, ensure_ascii=False), encoding="utf-8")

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
            b = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = b.new_page(viewport={"width": 1440, "height": 900})
            page.goto(base + "/timeline")
            page.wait_for_timeout(500)
            page.click("#bTr")
            page.fill("#twords", str(words))
            page.fill("#tmedia", str(media))
            page.locator("#trwrap .btn").first.click()
            page.wait_for_selector(".w", timeout=10000)
            check("the words are drawn as chips", page.locator(".w").count() == len(WORDS),
                  f"{page.locator('.w').count()} chips")
            check("an unsure word is marked", page.locator(".w.low").count() == 1,
                  f"{page.locator('.w.low').count()} low-confidence")

            page.locator(".w").nth(2).click()          # remove الكهف
            check("clicking a word removes it", page.locator(".w.del").count() == 1)
            page.check("#tok")
            page.locator("#trwrap .btn.pri").click()
            page.wait_for_timeout(900)

            st = get(base + "/api/timeline")
            clips = st["doc"]["clips"]
            check("the timeline follows the words", len(clips) == 4, f"{len(clips)} clips (2 pieces x V1+A1)")
            from o1montage import transcript as TR
            kept = sum(b - a for a, b in TR.spans(TR.load(words)["words"], drop=[2]))
            full = sum(b - a for a, b in TR.spans(TR.load(words)["words"]))
            check("the removed word is gone from the cut",
                  abs(st["duration"] - kept) < 0.12 and st["duration"] < full - 0.3,
                  f"duration={st['duration']}s vs kept={round(kept,2)}s full={round(full,2)}s")
            srt = media.with_name("clip.reviewed.srt")
            check("a reviewed SRT is written", srt.is_file() and "الكهف" not in srt.read_text(encoding="utf-8"))
            page.screenshot(path=str(shots / "transcript_page.png"))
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
