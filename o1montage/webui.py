"""Local visual editor: `01world-montage ui`. Pure standard library server, works on Windows, Linux and macOS."""
from __future__ import annotations
import json, os, re, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from . import mcp_server, looks, formats

WORK = Path(os.environ.get("O1M_WORK", Path.home() / "01world-montage-projects"))
QUEUE = None  # the export queue, built once WORK is known

HTML = (Path(__file__).parent / "ui.html").read_text(encoding="utf-8") if (Path(__file__).parent / "ui.html").exists() else "ui.html missing"
REEL_KEYS = ("style", "lang", "hook", "cta", "music", "preset", "broll", "transcript", "no_zoom", "no_zoom_ranges", "overrides",
             "pacing", "zoom_style", "transitions", "quality", "handle", "lower_third", "seed",
             "align", "hook_style", "echo", "hl_box", "cap_x", "cap_y", "cap_positions", "cap_motion", "cap_motion_dur", "cap_behind", "cap_guides",
             "cap_tilt", "cap_skew", "cap_persp", "cap_tilt_motion", "cap_tilts", "cap_preset", "cap_anim", "cap_anim_dur", "lut", "lut_strength", "music_db", "sfx", "bg_mode", "bg_color", "bg_color2", "bg_image", "bg_blur", "audio_add", "anime_look", "anime_morph", "anime_palette", "anime_night")
STORY_KEYS = ("style", "voice", "preset", "outro", "cta", "quality", "seed")
STUDIO = None


def studio():
    """The one open timeline for this editor server (M1). Made on first use, so starting the editor costs nothing extra."""
    global STUDIO
    if STUDIO is None:
        from . import timeline_ui
        STUDIO = timeline_ui.Studio(WORK)
    return STUDIO


def translate_setup():
    from . import translate as TR
    TR.set_work(WORK)
    return TR


def export_queue():
    """The one export queue for this editor session."""
    global QUEUE
    from . import export_queue as EQ
    if QUEUE is None:
        QUEUE = EQ.ExportQueue(WORK)
    return QUEUE


def timeline_post(what, b):
    s = studio()
    if what == "op":
        return s.op(b.get("op"), b.get("args") or {})
    if what == "undo":
        return s.undo()
    if what == "redo":
        return s.redo()
    if what == "new":
        return s.new(b.get("w", 1080), b.get("h", 1920), b.get("fps", 30))
    if what == "save":
        return s.save(b.get("name"))
    if what == "open":
        return s.open(b["name"])
    if what == "recovery":
        return s.take_recovery()
    if what == "restore":
        return s.restore(b["file"])
    if what == "render":
        return timeline_render_job()
    raise ValueError(f"unknown timeline action {what!r}")


def timeline_render_job():
    """Render the open timeline in the background, the same way the reel editor renders."""
    from . import timeline as T, timeline_render as R
    doc = studio().sess.doc
    out = WORK / "renders" / f"timeline-{int(time.time())}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    dur = round(T.duration(doc), 2)

    def fn(progress, **k):
        progress("render", 0.05)
        info = R.render_measured(doc, out)
        p = Path(info["output"])
        return {"output": str(p), "size": f"{p.stat().st_size / 1e6:.1f} MB", "duration": dur, "lufs": info["lufs"]}

    return mcp_server._job(fn, {}, wait=False)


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
        if u.path == "/timeline":
            p = Path(__file__).parent / "timeline.html"
            if not p.is_file():
                return self._send(404, {"error": "timeline page missing"})
            return self._send(200, p.read_text(encoding="utf-8").encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/translate":
            TR = translate_setup()
            return self._send(200, {**TR.status(), "size": TR.size()})
        if u.path == "/api/onboarding":
            return self._send(200, {"first_run": not (WORK / "onboarded").exists()})
        if u.path == "/api/plugins":
            from . import plugins as PL
            return self._send(200, {"plugins": PL.list_plugins(WORK)})
        if u.path == "/api/brand":
            from . import brand_kit as BK
            return self._send(200, {"kits": BK.kits(WORK)})
        if u.path == "/api/queue":
            return self._send(200, {"jobs": export_queue().list()})
        if u.path == "/api/timeline":
            try:
                return self._send(200, studio().state())
            except Exception as e:
                return self._send(400, {"error": f"{type(e).__name__}: {e}"})
        if u.path == "/api/timeline/snap":
            try:
                q = parse_qs(u.query)
                skip = [s for s in q.get("skip", [""])[0].split(",") if s]
                return self._send(200, {"t": studio().snap(float(q["t"][0]), float(q.get("tol", ["0.1"])[0]), skip)})
            except Exception as e:
                return self._send(400, {"error": f"{type(e).__name__}: {e}"})
        if u.path == "/api/timeline/versions":
            try:
                return self._send(200, {"versions": studio().versions()})
            except Exception as e:
                return self._send(400, {"error": f"{type(e).__name__}: {e}"})
        if u.path == "/api/transcript":
            try:
                from . import transcript as TR
                from . import timeline_ui as U
                q = parse_qs(u.query)
                words = TR.load(U.safe_media(q["words"][0], WORK))
                drop = [int(x) for x in (q.get("drop", [""])[0].split(",")) if x.strip()]
                return self._send(200, {"words": words["words"], "rtl": words["rtl"],
                                        "text": TR.text(words["words"], drop), "spans": TR.spans(words["words"], drop),
                                        "unsure": TR.unsure(words["words"], drop), "srt": TR.srt(words["words"], drop)})
            except Exception as e:
                return self._send(400, {"error": f"{type(e).__name__}: {e}"})
        if u.path == "/api/timeline/proxy":
            try:
                from . import proxy as P, timeline_ui as U
                q = parse_qs(u.query)
                src = U.safe_media(q["path"][0], WORK)
                short = max(120, min(1080, int(float(q.get("short", ["540"])[0]))))
                self._send(200, {"path": str(P.make(src, short=short)), "short": short})
            except Exception as exc:
                self._send(400, {"error": str(exc)})
            return
        if u.path in ("/api/timeline/thumb", "/api/timeline/wave"):
            try:
                from . import timeline_media as M, timeline_ui as U
                q = parse_qs(u.query)
                p = U.safe_media(q["path"][0], WORK)
                t0, t1 = float(q.get("t0", ["0"])[0]), float(q.get("t1", ["1"])[0])
                if u.path.endswith("thumb"):
                    data = M.strip(p, t0, t1, int(q.get("n", ["6"])[0]), int(q.get("h", ["72"])[0]), WORK)
                else:
                    data = M.wave(p, t0, t1, int(q.get("w", ["600"])[0]), int(q.get("h", ["64"])[0]), WORK)
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                self.wfile.write(data)
                return
            except Exception as e:
                return self._send(400, {"error": f"{type(e).__name__}: {e}"})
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
            if u.path == "/api/translate/start":
                return self._send(200, translate_setup().start())
            if u.path == "/api/translate/try":
                b = json.loads(raw or b"{}")
                return self._send(200, {"lines": translate_setup().translate([str(x) for x in (b.get("lines") or [])])})
            if u.path == "/api/onboarding/done":
                (WORK / "onboarded").write_text("1", encoding="utf-8")
                return self._send(200, {"first_run": False})
            if u.path == "/api/plugins/run":
                from . import plugins as PL
                b = json.loads(raw or b"{}")
                st = studio()
                with st.lock:
                    made = PL.run(WORK, b.get("id") or "", st.sess.doc)
                    st.sess.do(st._replace, made, label="plugin")
                    st._maybe_autosave()
                return self._send(200, st.state())
            if u.path == "/api/agent/build":
                from . import agent_build as AB
                b = json.loads(raw or b"{}")
                st = studio()
                files = [{"path": m["path"], "kind": m["kind"], "dur": float(m.get("dur") or 0)}
                         for m in st.sess.doc.get("media", {}).values()]
                made = AB.build(files, b.get("request") or "")
                with st.lock:
                    st.sess.do(st._replace, made["doc"], label="agent_build")
                    st._maybe_autosave()
                out = st.state()
                out.update({"summary": made["summary"], "plan": made["plan"]})
                return self._send(200, out)
            if u.path == "/api/variants/make":
                from . import ad_variants as AV
                b = json.loads(raw or b"{}")
                doc = studio().sess.doc
                rows = AV.save_all(doc, AV.plan(doc, int(b.get("n") or 10)), WORK)
                chart = AV.chart(rows, WORK / "variants" / "chart.png")
                return self._send(200, {"rows": rows, "chart": str(chart)})
            if u.path == "/api/brand/save-look":
                from . import brand_kit as BK
                b = json.loads(raw or b"{}")
                st = studio()
                look = BK.grab(st.sess.doc, b["cid"])
                BK.save_look(b.get("name") or "قالب", WORK, look, b.get("kit") or BK.DEFAULT_KIT)
                return self._send(200, {"kits": BK.kits(WORK), "look": look})
            if u.path == "/api/brand/apply":
                from . import brand_kit as BK
                b = json.loads(raw or b"{}")
                st = studio()
                look = BK.look(b.get("name") or "", WORK, b.get("kit") or BK.DEFAULT_KIT)
                with st.lock:
                    st.sess.do(BK.apply, b["cid"], look, label="apply_look")
                out = st.state(); out["applied"] = b["cid"]
                return self._send(200, out)
            if u.path == "/api/brand/delete-look":
                from . import brand_kit as BK
                b = json.loads(raw or b"{}")
                BK.delete_look(b.get("name") or "", WORK, b.get("kit") or BK.DEFAULT_KIT)
                return self._send(200, {"kits": BK.kits(WORK)})
            if u.path == "/api/queue/add":
                from . import export_settings as ES
                b = json.loads(raw or b"{}")
                doc = studio().sess.doc
                st = ES.resolve(doc, b.get("preset") or "native", b.get("fps"), b.get("crf"))
                return self._send(200, export_queue().add(doc, b.get("name") or "", settings=st))
            if u.path == "/api/queue/run":
                return self._send(200, export_queue().run())
            if u.path == "/api/queue/clear":
                return self._send(200, {"jobs": export_queue().clear()})
            if u.path == "/api/timeline/deliver":
                from . import timeline as T, timeline_render as R
                doc = studio().sess.doc
                out = WORK / "renders" / f"deliver-{int(time.time())}.mp4"
                out.parent.mkdir(parents=True, exist_ok=True)
                return self._send(200, R.deliver(doc, out))
            if u.path == "/api/timeline/waveform":
                from . import timeline_render as R
                b = json.loads(raw or b"{}")
                out = WORK / "scopes" / f"wave-{int(time.time() * 1000)}.png"
                return self._send(200, {"path": R.waveform(studio().sess.doc, b["cid"], out, float(b.get("seconds", 2)))})
            if u.path == "/api/timeline/scopes":
                from . import timeline_render as R
                b = json.loads(raw or b"{}")
                return self._send(200, R.scopes(studio().sess.doc, b["cid"], float(b.get("seconds", 2))))
            if u.path == "/api/timeline/ab":
                from . import timeline_render as R
                b = json.loads(raw or b"{}")
                out = WORK / "ab" / f"{int(time.time() * 1000)}"
                return self._send(200, R.clip_ab(studio().sess.doc, b["cid"], out, float(b.get("seconds", 6))))
            if u.path == "/api/transcript/apply":
                b = json.loads(raw or b"{}")
                return self._send(200, studio().load_transcript(b["words"], b["media"], b.get("drop") or [],
                                                               bool(b.get("reviewed")), b.get("settings") or {}))
            if u.path.startswith("/api/timeline/"):
                return self._send(200, timeline_post(u.path.rsplit("/", 1)[1], json.loads(raw or b"{}")))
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
