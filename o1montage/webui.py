"""Local visual editor: `01world-montage ui`. Pure standard library server, works on Windows, Linux and macOS."""
from __future__ import annotations
import json, os, re, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from . import mcp_server, looks, formats

WORK = Path(os.environ.get("O1M_WORK", Path.home() / "01world-montage-projects"))
HTML = (Path(__file__).parent / "ui.html").read_text(encoding="utf-8") if (Path(__file__).parent / "ui.html").exists() else "ui.html missing"
REEL_KEYS = ("style", "lang", "hook", "cta", "music", "preset", "broll", "transcript", "no_zoom", "no_zoom_ranges", "overrides",
             "pacing", "zoom_style", "transitions", "quality", "handle", "lower_third", "seed",
             "align", "hook_style", "echo", "hl_box", "cap_x", "cap_y", "cap_positions", "cap_motion", "cap_motion_dur", "cap_behind", "cap_guides",
             "cap_tilt", "cap_skew", "cap_persp", "cap_tilt_motion", "cap_tilts", "cap_preset", "cap_anim", "cap_anim_dur", "lut", "lut_strength", "music_db", "sfx", "bg_mode", "bg_color", "bg_color2", "bg_image", "bg_blur", "audio_add", "anime_look", "anime_morph", "anime_palette", "anime_night")
STORY_KEYS = ("style", "voice", "preset", "outro", "cta", "quality", "seed")


def _safe(p):
    p = Path(p).resolve()
    ok = [WORK.resolve(), Path.home().resolve()]
    if not any(str(p).startswith(str(o)) for o in ok) or not p.is_file():
        raise PermissionError("file not allowed")
    return p


def start_job(body):
    from . import api
    WORK.mkdir(parents=True, exist_ok=True)
    out = str(WORK / f"render-{int(time.time())}.mp4")
    if body.get("mode") == "stickman":
        from . import stickman as SK
        ext = {"webm": ".webm", "gif": ".gif", "mp4": ".mp4"}.get(body.get("format", "mp4"), ".mp4")
        out = out.replace(".mp4", ext)
        cm = body.get("commands") or ""
        common = {k: body[k] for k in ("style", "color", "expression") if body.get(k)}
        if body.get("video"):
            video = str(_safe(body["video"]))
            out = out.replace(ext, ".mp4")
            fn = lambda progress, **k: SK.overlay(video, out, cm, size=float(body.get("size", 0.34)), **{q: v for q, v in k.items() if q != "progress"})
        else:
            W, H, hf = SK.ratio_size(body.get("ratio", "vertical"), 0.5)
            fn = lambda progress, **k: SK.export(cm, out, W, H, 30, height_frac=hf, **{q: v for q, v in k.items() if q != "progress"})
        return mcp_server._job(fn, common, wait=False)
    if body.get("mode") == "story":
        kw = {k: body[k] for k in STORY_KEYS if body.get(k) not in (None, "")}
        fn = lambda progress, **k: api.story(body.get("script") or None, body.get("idea") or None, out, progress=progress, **k)
    else:
        video = str(_safe(body["video"]))
        kw = {k: body[k] for k in REEL_KEYS if body.get(k) not in (None, "", [], {})}
        def fn(progress, **k):
            r = api.reel(video, out, progress=progress, **k)
            formats.record(WORK, r, k.get("quality"))
            return r
    return mcp_server._job(fn, kw, wait=False)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self._send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/options":
            from . import captions
            return self._send(200, {**looks.describe(), "styles": list(getattr(captions, "STYLES", []) or ["hormozi", "mrbeast", "behind", "podcast", "cinematic", "motion3d", "numbers"])})
        if u.path == "/api/peaks":
            try:
                from . import audio as _A
                return self._send(200, {"peaks": _A.peaks(_safe(parse_qs(u.query)["path"][0]))})
            except Exception as e:
                return self._send(403, {"error": str(e)})
        if u.path == "/api/probe":
            try:
                from . import common
                p = _safe(parse_qs(u.query)["path"][0])
                w, h = common.video_size(p)
                return self._send(200, {"width": w, "height": h, "duration": round(common.media_duration(p), 2)})
            except Exception as e:
                return self._send(400, {"error": str(e)})
        if u.path == "/api/formats":
            try:
                from . import engine
                q = parse_qs(u.query)
                f = lambda k: float(q[k][0]) if q.get(k, [""])[0] else 0
                return self._send(200, formats.describe(engine.PRESETS, int(f("w")), int(f("h")), f("duration"),
                                                        q.get("quality", ["standard"])[0], formats.load(WORK)))
            except Exception as e:
                return self._send(400, {"error": str(e)})
        if u.path == "/api/library":
            from . import textlib
            return self._send(200, {"items": textlib.catalog()})
        if u.path == "/api/thumb":
            from . import textlib
            q = parse_qs(u.query)
            try:
                kind, ident, lang = q["kind"][0], q["id"][0], q.get("lang", ["ar"])[0]
                if kind not in ("style", "anim") or lang not in ("ar", "en"):
                    raise ValueError("bad kind or lang")
                known = {i["id"] for i in textlib.catalog() if i["kind"] == kind}
                if ident not in known:
                    raise ValueError("unknown id")
                return self._send(200, textlib.thumb_png(kind, ident, lang), "image/png")
            except Exception as e:
                return self._send(400, {"error": str(e)})
        if u.path == "/api/projects":
            from . import projects
            return self._send(200, {"projects": projects.listing(WORK)})
        if u.path == "/api/project":
            from . import projects
            try:
                return self._send(200, projects.load(parse_qs(u.query)["name"][0], WORK))
            except Exception as e:
                return self._send(404, {"error": str(e)})
        if u.path.startswith("/api/job/"):
            j = mcp_server.JOBS.get(u.path.rsplit("/", 1)[1])
            return self._send(200 if j else 404, j or {"error": "no such job"})
        if u.path.startswith("/fonts/"):
            from .common import ROOT
            f = (Path(ROOT) / "fonts" / Path(u.path).name)
            if f.is_file() and f.suffix == ".ttf":
                return self._send(200, f.read_bytes(), "font/ttf")
            return self._send(404, {"error": "no font"})
        if u.path == "/file":
            try:
                p = _safe(parse_qs(u.query)["path"][0])
            except Exception as e:
                return self._send(403, {"error": str(e)})
            data = p.read_bytes()
            rng = self.headers.get("Range")
            ct = {".mp4": "video/mp4", ".webm": "video/webm", ".gif": "image/gif", ".png": "image/png"}.get(p.suffix, "application/octet-stream")
            if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
                a = int(m.group(1) or 0); b = int(m.group(2)) if m.group(2) else len(data) - 1
                chunk = data[a:b + 1]
                self.send_response(206); self.send_header("Content-Type", ct)
                self.send_header("Content-Range", f"bytes {a}-{b}/{len(data)}"); self.send_header("Content-Length", str(len(chunk)))
                self.send_header("Accept-Ranges", "bytes"); self.end_headers(); self.wfile.write(chunk); return
            self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data)))
            self.send_header("Accept-Ranges", "bytes"); self.end_headers(); self.wfile.write(data); return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        try:
            if u.path == "/api/upload":
                name = re.sub(r"[^\w.\- ]", "_", parse_qs(u.query).get("name", ["upload.mp4"])[0])
                (WORK / "uploads").mkdir(parents=True, exist_ok=True)
                p = WORK / "uploads" / f"{int(time.time())}-{name}"
                p.write_bytes(raw)
                return self._send(200, {"path": str(p)})
            if u.path == "/api/edl":
                from . import edl
                b = json.loads(raw or b"{}")
                src = _safe(b["video"])
                out = WORK / "edits" / f"{src.stem.split('.e')[0]}.e{int(time.time() * 1000)}.mp4"
                d = edl.apply(src, out, b["segments"])
                return self._send(200, {"output": str(out), "duration": round(d, 3), "size": f"{out.stat().st_size / 1e6:.1f} MB"})
            if u.path in ("/api/project/save", "/api/project/delete"):
                from . import projects
                b = json.loads(raw or b"{}")
                if u.path.endswith("save"):
                    return self._send(200, projects.save(b["name"], b.get("state") or {}, WORK))
                return self._send(200, {"deleted": projects.delete(b["name"], WORK)})
            if u.path == "/api/render":
                return self._send(200, start_job(json.loads(raw or b"{}")))
        except Exception as e:
            return self._send(400, {"error": f"{type(e).__name__}: {e}"})
        self._send(404, {"error": "not found"})


def serve(host="127.0.0.1", port=8787, open_browser=True):
    WORK.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer((host, port), H)
    url = f"http://{host}:{port}/"
    print(f"01world-montage editor: {url}  (projects in {WORK})", file=sys.stderr, flush=True)
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
