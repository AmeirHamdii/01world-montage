"""Headless check of the M1 leftovers with real input: copy/paste, linked picture and sound, roll, slip, preview.

Starts the editor on a spare port with a temporary work folder, builds a 6 s clip, and drives Chrome with
real mouse and keyboard events. Every step is checked against the server's document, not against the picture alone.

Run:  python scripts/check_m1_leftovers.py [--shots DIR]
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


def made_id(st):
    m = st.get("made")
    return m["id"] if isinstance(m, dict) else m


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    shots = Path(args.shots or tempfile.mkdtemp(prefix="m1shots-"))
    shots.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="m1check-"))
    media = work / "clip.mp4"
    from o1montage.common import ffmpeg
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=320x480:rate=24", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-t", "6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(media)],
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
        st = post(base + "/api/timeline/op", {"op": "add_media", "args": {"path": str(media)}})
        mid = made_id(st)
        v = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))
        a = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "A1", "media": mid, "start": 0, "t_in": 0, "t_out": 2, "mode": "overwrite"}}))
        st = post(base + "/api/timeline/op", {"op": "link", "args": {"cid": v, "other": a}})

        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
            page = b.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda e: print("  page error:", e))
            page.on("console", lambda m: print("  console:", m.type, m.text) if m.type == "error" else None)

            def _bad(r):
                if r.status >= 400:
                    try:
                        print("  http", r.status, r.url.split("/api/")[-1][:60], r.text()[:160])
                    except Exception:
                        pass
            page.on("response", _bad)
            page.goto(base + "/timeline")
            page.wait_for_timeout(800)
            page.evaluate("pps=60;draw()")          # a fixed zoom so 8 s of timeline fits the window
            page.wait_for_timeout(200)
            PPS = 60.0

            def rect(sel):
                r = page.evaluate("""(sel)=>{const el=document.querySelector(sel);if(!el)return null;
                    const r=el.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}}""", sel)
                assert r, f"no element {sel}"
                return r

            def lane(tid="V1"):
                return rect(f'.lane[data-track="{tid}"]')

            def drag(x0, y0, dx, alt=False, shift=False):
                if alt:
                    page.keyboard.down("Alt")
                if shift:
                    page.keyboard.down("Shift")
                page.mouse.move(x0, y0)
                page.mouse.down()
                page.mouse.move(x0 + dx, y0, steps=8)
                page.mouse.up()
                if shift:
                    page.keyboard.up("Shift")
                if alt:
                    page.keyboard.up("Alt")

            # --- copy / paste ---
            c = rect(f'.clip[data-cid="{v}"]')
            page.mouse.click(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2)
            page.keyboard.press("Control+c")
            ln = lane()
            page.mouse.click(ln["x"] + 5.0 * PPS, ln["y"] + ln["height"] / 2)      # playhead at 5 s
            page.keyboard.press("Control+v")
            page.wait_for_timeout(900)
            doc = get(base + "/api/timeline")["doc"]
            pasted = [c2 for c2 in doc["clips"] if abs(c2["start"] - 5.0) < 0.06]
            check("paste puts a copy at the playhead", len(doc["clips"]) == 4 and len(pasted) == 2,
                  f"{len(doc['clips'])} clips, {len(pasted)} at 5.0 s")
            links = {c2["link"] for c2 in pasted}
            check("the pasted picture and sound are linked", len(links) == 1 and None not in links, str(links))
            page.screenshot(path=str(shots / "m1_paste.png"))

            # --- a linked move from the page ---
            before = {c2["id"]: c2["start"] for c2 in doc["clips"]}
            c = rect(f'.clip[data-cid="{v}"]')
            drag(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2, 1.0 * PPS)
            page.wait_for_timeout(700)
            doc = get(base + "/api/timeline")["doc"]
            now = {c2["id"]: c2["start"] for c2 in doc["clips"]}
            dv, da = now[v] - before[v], now[a] - before[a]
            check("dragging the picture takes the sound with it", abs(dv) > 0.2 and abs(dv - da) < 0.02,
                  f"picture {dv:+.2f}s, sound {da:+.2f}s")

            # --- slip: alt + drag the body ---
            c0 = [c2 for c2 in doc["clips"] if c2["id"] == v][0]
            c = rect(f'.clip[data-cid="{v}"]')
            drag(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2, 0.4 * PPS, alt=True)
            page.wait_for_timeout(700)
            doc = get(base + "/api/timeline")["doc"]
            c1 = [c2 for c2 in doc["clips"] if c2["id"] == v][0]
            check("alt+drag slips the source without moving the clip",
                  abs(c1["start"] - c0["start"]) < 0.02 and abs((c1["in"] - c0["in"]) - 0.4) < 0.1,
                  f"start {c1['start']:.2f}, in {c0['in']:.2f} -> {c1['in']:.2f}")

            # --- roll: two touching clips, alt + drag the cut ---
            doc = get(base + "/api/timeline")["doc"]
            v1 = [c2 for c2 in doc["clips"] if c2["track"] == "V1"]
            first = max(v1, key=lambda c2: c2["start"] + (c2["out"] - c2["in"]))
            end = first["start"] + (first["out"] - first["in"])
            st = post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid,
                                                                            "start": round(end, 3), "t_in": 3.0, "t_out": 5.0, "mode": "overwrite"}})
            second = made_id(st)
            page.evaluate("api('/api/timeline').then(s=>setState(s))")   # the clip was added through the API; refresh the page
            page.wait_for_timeout(700)
            doc = get(base + "/api/timeline")["doc"]
            total0 = sum(c2["out"] - c2["in"] for c2 in doc["clips"] if c2["track"] == "V1")
            print("  V1:", [(c2["id"], round(c2["start"], 3), round(c2["out"] - c2["in"], 3)) for c2 in doc["clips"] if c2["track"] == "V1"])
            print("  page sees:", page.evaluate("""(cid)=>{const c=clipOf(cid);
                const others=S.doc.clips.filter(o=>o.track===c.track&&o.id!==c.id).map(o=>[o.id,+o.start.toFixed(3),+(o.start+clipLen(o)).toFixed(3)]);
                return {cid:c.id,start:c.start,end:+(c.start+clipLen(c)).toFixed(3),others:others}}""", first["id"]))
            t = rect(f'.clip[data-cid="{first["id"]}"] .tl2')
            drag(t["x"] + 2, t["y"] + t["height"] / 2, 0.3 * PPS, alt=True)
            page.wait_for_timeout(800)
            doc = get(base + "/api/timeline")["doc"]
            first1 = [c2 for c2 in doc["clips"] if c2["id"] == first["id"]][0]
            second1 = [c2 for c2 in doc["clips"] if c2["id"] == second][0]
            total1 = sum(c2["out"] - c2["in"] for c2 in doc["clips"] if c2["track"] == "V1")
            check("alt+drag on a cut rolls it: one clip grows, the next shrinks",
                  abs(first1["out"] - first["out"]) > 0.1 and abs(total1 - total0) < 0.02
                  and abs((first1["start"] + first1["out"] - first1["in"]) - second1["start"]) < 0.02,
                  f"out {first['out']:.2f} -> {first1['out']:.2f}, total {total0:.2f} -> {total1:.2f}")

            # --- slide: a clip with neighbours on both sides moves, and both neighbours give way ---
            doc = get(base + "/api/timeline")["doc"]
            v1 = sorted([c2 for c2 in doc["clips"] if c2["track"] == "V1"], key=lambda c2: c2["start"])
            mid_clip = [c2 for c2 in v1 if c2["id"] == second][0]
            right_end = mid_clip["start"] + (mid_clip["out"] - mid_clip["in"])
            third = made_id(post(base + "/api/timeline/op", {"op": "add_clip", "args": {"track": "V1", "media": mid,
                                                                                       "start": round(right_end, 3), "t_in": 0.5, "t_out": 2.5, "mode": "overwrite"}}))
            page.evaluate("api('/api/timeline').then(s=>setState(s))")
            page.wait_for_timeout(700)
            doc = get(base + "/api/timeline")["doc"]
            left_c = [c2 for c2 in doc["clips"] if c2["id"] == first["id"]][0]
            mid_c = [c2 for c2 in doc["clips"] if c2["id"] == second][0]
            right_c = [c2 for c2 in doc["clips"] if c2["id"] == third][0]
            c = rect(f'.clip[data-cid="{second}"]')
            drag(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2, 0.2 * PPS, alt=True, shift=True)
            page.wait_for_timeout(800)
            doc = get(base + "/api/timeline")["doc"]
            left1 = [c2 for c2 in doc["clips"] if c2["id"] == first["id"]][0]
            mid1 = [c2 for c2 in doc["clips"] if c2["id"] == second][0]
            right1 = [c2 for c2 in doc["clips"] if c2["id"] == third][0]
            check("shift+alt+drag slides a clip between its neighbours",
                  abs(mid1["start"] - mid_c["start"] - 0.2) < 0.05
                  and abs((left1["out"] - left_c["out"]) - 0.2) < 0.05
                  and abs((right1["in"] - right_c["in"]) - 0.2) < 0.05
                  and abs((right1["start"] - right_c["start"]) - 0.2) < 0.05,
                  f"mid {mid_c['start']:.2f}->{mid1['start']:.2f}, left out {left_c['out']:.2f}->{left1['out']:.2f}, "
                  f"right in {right_c['in']:.2f}->{right1['in']:.2f}")

            # --- preview, and the proxy switch ---
            ln = lane()
            page.mouse.click(ln["x"] + 1.0 * PPS, ln["y"] + ln["height"] / 2)
            page.wait_for_timeout(900)
            shown = page.evaluate("getComputedStyle(document.getElementById('pv')).display")
            src = page.evaluate("document.getElementById('pv').src")
            check("the preview shows the frame under the playhead", shown == "block" and "/file?path=" in src, shown)
            page.screenshot(path=str(shots / "m1_preview.png"))
            page.check("#useProxy")
            page.wait_for_timeout(3000)
            info = page.inner_text("#pvInfo")
            check("the proxy switch feeds the preview from the proxy file", "proxy" in info, info)
            page.screenshot(path=str(shots / "m1_proxy.png"))
            page.select_option("#pvQ", "270")
            page.wait_for_timeout(3000)
            info2 = page.inner_text("#pvInfo")
            src2 = page.evaluate("document.getElementById('pv').src")
            check("the quality switch plays a half-size proxy", "1/2" in info2 and "-270" in src2 and src2 != src, info2)
            page.screenshot(path=str(shots / "m1_quality.png"))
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
