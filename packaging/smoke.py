"""Smoke test for a packaged build: start it, upload a clip, add it, render, and check the file that came out.

Runs against the packaged executable on any platform, so the same script proves the Windows build in CI and a
local build here. Nothing is mocked: the server is the packaged one and the render is a real ffmpeg render.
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


def free_port() -> int:
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode())


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--work", default="")
    ap.add_argument("--ui", action="store_true", help="also open the editor page in Chrome and check it draws")
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    exe = Path(args.exe)
    if not exe.is_file():
        print(f"FAIL the build is not there: {exe}")
        return 1
    work = Path(args.work or tempfile.mkdtemp(prefix="smoke-"))
    work.mkdir(parents=True, exist_ok=True)

    from imageio_ffmpeg import get_ffmpeg_exe
    src = work / "src.mp4"
    subprocess.run([get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc2=size=540x960:rate=30", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)

    port = free_port()
    env = {**os.environ, "O1M_WORK": str(work)}
    t0 = time.time()
    proc = subprocess.Popen([str(exe), "--no-open", "--port", str(port)], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    fails = []
    try:
        ok = False
        for _ in range(120):
            try:
                get(base + "/api/timeline"); ok = True; break
            except Exception:
                time.sleep(0.25)
        print(("PASS" if ok else "FAIL") + f" the packaged app answers  ({(time.time() - t0) * 1000:.0f} ms)")
        if not ok:
            fails.append("no answer")

        raw = src.read_bytes()
        req = urllib.request.Request(base + "/api/upload?name=smoke.mp4", data=raw,
                                     headers={"Content-Type": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=120) as r:
            up = json.loads(r.read().decode())
        print(("PASS" if up.get("path") else "FAIL") + f" the file uploads  ({up.get('path')})")
        if not up.get("path"):
            fails.append("upload")

        made = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": up["path"]}})["made"]["id"]
        post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": made, "start": 0.0, "t_in": 0.0, "t_out": 2.0}})
        job = post(base + "/api/timeline/render", {})
        jid = job.get("job_id") or job.get("id")
        st = {}
        for _ in range(240):
            st = get(base + f"/api/job/{jid}")
            if st.get("status") in ("done", "error"):
                break
            time.sleep(0.5)
        out = (st.get("result") or {}).get("output") or ""
        good = st.get("status") == "done" and out and Path(out).is_file() and Path(out).stat().st_size > 20_000
        print(("PASS" if good else "FAIL") + f" it renders a real file  ({st.get('status')}, {out})")
        if not good:
            fails.append("render")
        if good:
            from o1montage.export_settings import probe
            info = probe(out)
            size_ok = (info["w"], info["h"]) == (1080, 1920)
            print(("PASS" if size_ok else "FAIL") + f" the file is the right size  ({info['w']}x{info['h']})")
            if not size_ok:
                fails.append("size")

        if args.ui:
            from playwright.sync_api import sync_playwright
            shots = Path(args.shots or work)
            shots.mkdir(parents=True, exist_ok=True)
            with sync_playwright() as pw:
                br = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
                page = br.new_page(viewport={"width": 1440, "height": 1000})
                page.goto(base + "/timeline")
                page.wait_for_timeout(1500)
                clips = page.eval_on_selector_all(".clip", "els => els.length")
                print(("PASS" if clips >= 1 else "FAIL") + f" the editor page draws the timeline  ({clips} clips)")
                if clips < 1:
                    fails.append("ui-timeline")
                has_render = page.eval_on_selector_all("#bRender", "els => els.length")
                print(("PASS" if has_render == 1 else "FAIL") + " the render button is on the page")
                if has_render != 1:
                    fails.append("ui-render-button")
                page.screenshot(path=str(shots / "packaged_editor.png"))
                br.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
    print("RESULT " + ("OK" if not fails else "FAILED: " + ", ".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
