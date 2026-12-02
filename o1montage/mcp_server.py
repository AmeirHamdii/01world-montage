"""Minimal Model Context Protocol server (JSON-RPC 2.0). No extra dependencies.
Transports: stdio (Claude Desktop, Cursor, Gemini CLI, Codex...) and HTTP POST /mcp (remote clients; put it behind HTTPS).
Set O1M_MCP_TOKEN to require 'Authorization: Bearer <token>' on HTTP."""
from __future__ import annotations
import json, os, sys, threading, time, traceback, uuid
from pathlib import Path
from . import __version__, api

PROTOCOL = "2025-03-26"
JOBS: dict = {}

STYLE_ENUM = ["hormozi", "mrbeast", "behind", "podcast", "cinematic", "motion3d", "numbers"]
PRESET_ENUM = ["tiktok", "shorts", "reels", "square", "landscape", "preview"]


def _t(name, desc, props, required=()):
    return {"name": name, "description": desc, "inputSchema": {"type": "object", "properties": props, "required": list(required)}}


S = lambda d: {"type": "string", "description": d}
TOOLS = [
    _t("make_reel", "Turn a raw video file into a finished vertical reel: silence cut, beat-synced zoom cuts, Arabic word-timed captions in one of 7 styles, SFX, music, optional stock b-roll, hook, CTA. Returns the output path. Set wait=false to get a job_id and poll get_job.",
       {"video": S("Path to the raw video"), "style": {"type": "string", "enum": STYLE_ENUM}, "lang": S("Speech language code, default ar"),
        "hook": S("Big title for the first seconds"), "cta": S("End card text"), "music": S("auto, none, hype, chill, cinematic or a file path"),
        "preset": {"type": "string", "enum": PRESET_ENUM}, "pacing": {"type": "string", "enum": ["relaxed", "balanced", "fast", "hyper"], "description": "cut pacing"}, "zoom_style": {"type": "string", "enum": ["none", "contextual", "gentle", "smooth", "punchy", "cinematic", "dynamic", "creator"], "description": "default none; zoom only when the video needs it (contextual = emphasis moments only)"}, "no_zoom": {"type": "boolean", "description": "true = no zoom at all"}, "no_zoom_ranges": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}, "description": "[[start,end],...] seconds with zoom off"}, "overrides": {"type": "object", "description": "per-shot edits {index: {zoom, effect}} from a previous result timeline"}, "transitions": {"type": "string", "enum": ["mixed", "smooth", "energetic", "clean", "cut"]}, "quality": {"type": "string", "enum": ["draft", "standard", "high"]}, "broll": {"type": "string", "enum": ["auto", "off"]}, "transcript": S("Known text to use instead of speech recognition"),
        "output": S("Output file path (optional)"), "wait": {"type": "boolean", "description": "default true"}}, ["video"]),
    _t("make_story", "Build a video from an idea or a script: Egyptian Arabic voiceover, auto visuals (stock, motion graphics, 3D), captions, music, SFX. Give 'script' (one scene per line, or YAML) or 'idea'.",
       {"script": S("Scenes text, one per line, or YAML/JSON"), "idea": S("Short idea; a draft script is generated"), "style": {"type": "string", "enum": STYLE_ENUM},
        "voice": S("egypt-male, egypt-female, saudi-male, saudi-female, uae-male, uae-female, english-male, english-female"),
        "preset": {"type": "string", "enum": PRESET_ENUM}, "quality": {"type": "string", "enum": ["draft", "standard", "high"]}, "outro": {"type": "boolean"}, "cta": S("Outro text"), "output": S("Output path"), "wait": {"type": "boolean"}}),
    _t("produce_reel", "Editing agent: give an idea or a story and get a finished reel (script, scenes, Egyptian Arabic voiceover, captions, cuts, QA). Uses the server's LLM if configured, local rules otherwise. Give 'video' to edit your footage instead of building a story.",
       {"idea": S("The idea or story"), "video": S("Optional raw footage path"), "scenes": {"type": "number"}, "lang": S("ar or en"), "quality": {"type": "string", "enum": ["draft", "standard", "high"]},
        "plan_only": {"type": "boolean", "description": "only return the plan"}, "output": S("Output path"), "wait": {"type": "boolean"}}, ["idea"]),
    _t("make_highlights", "Find the best moments of a long video (word density, voice energy, hook cues, numbers) and cut each into a finished reel. Arabic needs a reviewed words list.",
       {"video": S("Path to the long video"), "out_dir": S("Output folder"), "count": {"type": "number"}, "min": {"type": "number"}, "max": {"type": "number"}, "lang": S("ar or en"),
        "words": {"type": "array", "items": {"type": "object"}, "description": "reviewed [{w,start,end}] for the whole video (recommended for Arabic)"}, "find_only": {"type": "boolean"},
        "quality": {"type": "string", "enum": ["draft", "standard", "high"]}, "look": {"type": "string", "enum": ["pro-clean", "neon-creator"]}, "wait": {"type": "boolean"}}, ["video"]),
    _t("search_icons", "Search the built-in AR/EN icon catalogue. Fixed library, not arbitrary image generation.",
       {"query": S("Search words"), "category": S("business, technology, communication, finance, editing, food, shapes, social")}),
    _t("illustrate", "Local fixed concept library, not free-form text-to-image. Brand SVG/PNG or silent MP4; no network/models. No zoom.",
       {"concept": S("Icon ID or exact Arabic meaning, see search_icons"), "output": S("SVG, PNG or MP4"), "size": {"type": "integer"}, "animate": {"type": "boolean"}, "transparent": {"type": "boolean"}}, ["concept", "output"]),
    _t("make_lyric", "Beat-grid lyric video from reviewed phrases, photos and licensed audio. Static framing. Optional cutout uses supplied transparent PNGs, no automatic segmentation.",
       {"audio": S("Audio path"), "lyrics": S("Reviewed phrase file"), "photos": {"type": "array", "items": {"type": "string"}}, "output": S("Output path"),
        "photo_treatment": {"type": "string", "enum": ["auto", "cutout"]}, "bpm": {"type": "number"}, "wait": {"type": "boolean"}}, ["audio", "lyrics", "photos", "output"]),
    _t("make_stickman", "Stickman animation from text commands (walk, run, jump, wave, dance, punch, kick, celebrate, sit, bow, think, clap, point, shrug, fall; durations, left/right, say \"text\", expressions; English or Arabic). Output .webm (transparent), .gif or .mp4, or overlay on a video.",
       {"commands": S("e.g. walk 2, wave 1.5 say \"Hi\", jump"), "output": S("Output path (.webm, .gif, .mp4)"), "video": S("Optional video to overlay on"), "style": {"type": "string", "enum": ["classic", "bold", "friendly", "neon"]},
        "color": S("#RRGGBB"), "expression": {"type": "string", "enum": ["happy", "sad", "angry", "surprised", "neutral"]}, "ratio": {"type": "string", "enum": ["vertical", "square", "wide"]},
        "scale": {"type": "number"}, "x": {"type": "number"}, "ground": {"type": "number"}, "size": {"type": "number"}, "start": {"type": "number"}, "wait": {"type": "boolean"}}, ["commands"]),
    _t("analyze_video", "Measure a reference video: cut rate, motion, face size range, loudness (research use: your own or licensed videos).", {"video": S("Path to the video")}, ["video"]),
    _t("list_parameters", "List every reel parameter with type, default and allowed values.", {}),
    _t("get_job", "Status and result of a background job.", {"job_id": S("Job id")}, ["job_id"]),
    _t("qa_check", "Quality-check a finished video (decode, duration, black/frozen frames, loudness, clipping, caption glyphs) and write a contact sheet image.",
       {"video": S("Path"), "max_seconds": {"type": "number"}, "transcript": S("Caption text to check glyph coverage")}, ["video"]),
    _t("add_accents", "Keyword punch (one big word on the spoken word) and hand-drawn draw-on strokes over a finished video, timed from word timings. No zoom. check_only=true reports crowding without rendering; replace_caption=true puts punch words in place of the caption pill; a punch word with no legal place fails and renders nothing.",
       {"video": S("Path"), "output": S("Output path"), "words": {"type": "array", "description": "[{w,start,end}] word timings (reviewed text)", "items": {"type": "object"}},
        "items": {"type": "array", "description": "[{type: punch|stroke, word|at, text, size, pos, shape, box, dur, keep_caption...}] see docs/accents.md", "items": {"type": "object"}},
        "check_only": {"type": "boolean"}, "auto_place": {"type": "boolean"}, "replace_caption": {"type": "boolean"}}, ["video", "items"]),
    _t("plan_cuts", "Propose cut points on phrase starts from word timings (fast in the hook, slower after) and warn about shots longer than max_shot. With video, also checks that video's existing cuts and, with changes=true, its on-screen element changes.",
       {"words": {"type": "array", "items": {"type": "object"}, "description": "[{w,start,end}]"}, "total": {"type": "number"}, "hook_seconds": {"type": "number"}, "hook_every": {"type": "number"},
        "body_every": {"type": "number"}, "max_shot": {"type": "number"}, "video": S("Optional rendered video to check"), "changes": {"type": "boolean"}}, ["words"]),
    _t("transcribe", "Speech to timed words.", {"video": S("Path"), "lang": S("ar, en, auto..."), "model": S("tiny, base, small, medium")}, ["video"]),
    _t("voiceover", "Generate an Arabic (or English) voiceover WAV with word timings.", {"text": S("Text"), "voice": S("Voice name"), "rate": S("e.g. +10%"), "output": S("Output path")}, ["text"]),
    _t("find_stock", "Find a free stock image/video (local library, Wikimedia Commons, Openverse). Accepts Arabic or English.", {"query": S("Search words"), "prefer": {"type": "string", "enum": ["image", "video"]}}, ["query"]),
    _t("list_styles", "List the 7 caption styles.", {}),
    _t("preview_styles", "Render one image showing all caption styles.", {"text": S("Sample Arabic text"), "output": S("Output path")}),
    _t("make_thumbnail", "Pick a sharp frame and add a big title.", {"video": S("Path"), "title": S("Cover title"), "at": {"type": "number"}, "output": S("Output path")}, ["video"]),
    _t("doctor", "Check the installation (ffmpeg, fonts, Arabic shaping, models).", {}),
]


def _extend_reel_schema():
    """Every reel parameter in the registry is a make_reel argument, so new options reach MCP clients automatically."""
    from .params import REEL_PARAMS
    typ = {"str": "string", "bool": "boolean", "int": "number", "float": "number", "list": "array", "dict": "object"}
    props = next(t for t in TOOLS if t["name"] == "make_reel")["inputSchema"]["properties"]
    for q in REEL_PARAMS:
        if q["name"] not in props:
            d = {"type": typ.get(q["type"], "string"), "description": q["help"]}
            if q["type"] == "list":
                d["items"] = {}
            if q.get("choices"):
                d["enum"] = list(q["choices"])
            props[q["name"]] = d


_extend_reel_schema()


def _job(fn, kwargs, wait=True):
    jid = uuid.uuid4().hex[:10]
    JOBS[jid] = {"id": jid, "status": "running", "started": time.time(), "stage": "start"}

    def prog(stage, frac=0.0):
        JOBS[jid]["stage"] = f"{stage} {int(frac*100)}%"

    def work():
        try:
            kwargs["progress"] = prog
            JOBS[jid]["result"] = fn(**kwargs)
            JOBS[jid]["status"] = "done"
        except Exception as e:
            JOBS[jid]["status"] = "error"
            JOBS[jid]["error"] = f"{type(e).__name__}: {e}"
            JOBS[jid]["trace"] = traceback.format_exc()[-1200:]

    th = threading.Thread(target=work, daemon=True)
    th.start()
    if wait:
        th.join()
        j = JOBS[jid]
        if j["status"] == "error":
            raise RuntimeError(j["error"])
        return {**j["result"], "job_id": jid}
    return {"job_id": jid, "status": "running"}


def call_tool(name, a):
    wait = a.pop("wait", True)
    if name == "make_reel":
        from .params import NAMES
        kw = {k: a[k] for k in a if k in NAMES}
        def _reel(progress, **k):
            from .asr import CaptionReviewRequired
            try:
                return api.reel(a["video"], a.get("output"), progress=progress, **k)
            except CaptionReviewRequired as e:
                return {"status": "needs_review", "message": str(e), "review_srt": e.srt, "review_words_json": e.words,
                        "next": "fix the words, then call make_reel again with words_override, or confirm_captions=true to accept the machine text"}
        return _job(_reel, kw, wait)
    if name == "make_story":
        kw = {k: a[k] for k in ("style", "voice", "preset", "outro", "cta", "quality") if k in a}
        return _job(lambda progress, **k: api.story(a.get("script"), a.get("idea"), a.get("output"), progress=progress, **k), kw, wait)
    if name == "produce_reel":
        from . import agent
        if a.get("plan_only"):
            return agent.plan_only(a["idea"], int(a.get("scenes", 6)), a.get("lang", "ar"), bool(a.get("video")))
        kw = {"video": a.get("video"), "scenes": int(a.get("scenes", 6)), "lang": a.get("lang", "ar"), "quality": a.get("quality", "standard")}
        return _job(lambda progress, **k: agent.produce(a["idea"], a.get("output"), progress=progress, **k), kw, wait)
    if name == "make_highlights":
        from . import highlights as H
        if a.get("find_only"):
            w = a.get("words") or api.transcribe(a["video"], a.get("lang", "ar"))["words"]
            return H.find_highlights(a["video"], w, int(a.get("count", 5)), a.get("min", 20), a.get("max", 45))
        kw = {k: a[k] for k in ("quality", "look") if k in a}
        return _job(lambda progress, **k: {"clips": H.make_highlights(a["video"], a.get("out_dir", "highlights"), a.get("words"), int(a.get("count", 5)), a.get("min", 20), a.get("max", 45), a.get("lang", "ar"), progress=progress, **k)}, kw, wait)
    if name == "search_icons":
        from .icon_library import search
        return {"icons":search(a.get("query",""),a.get("category"))}
    if name == "illustrate":
        from . import illustrate as IL
        return IL.generate(a["concept"], a["output"], size=a.get("size",720), animate=a.get("animate",False), transparent=a.get("transparent",False))
    if name == "make_lyric":
        from . import lyric as LY
        return _job(lambda progress: LY.lyric(a["audio"], a["lyrics"], a["photos"], a["output"],
                    bpm=a.get("bpm"), photo_treatment=a.get("photo_treatment", "auto")), {}, wait)
    if name == "make_stickman":
        from . import stickman as SK
        out = a.get("output") or ("stickman.mp4" if a.get("video") else "stickman.webm")
        common = {k: a[k] for k in ("style", "color", "expression") if k in a}
        if a.get("video"):
            return _job(lambda progress, **k: SK.overlay(a["video"], out, a["commands"], x=a.get("x", 0.2), ground=a.get("ground", 0.92), size=a.get("size", 0.34), start=a.get("start", 0.0), **{q: v for q, v in k.items() if q != "progress"}), common, wait)
        W, H, hf = SK.ratio_size(a.get("ratio", "vertical"), a.get("scale", 0.5))
        return _job(lambda progress, **k: SK.export(a["commands"], out, W, H, 30, height_frac=hf, **{q: v for q, v in k.items() if q != "progress"}), common, wait)
    if name == "add_accents":
        from . import accents as AC
        out = a.get("output") or str(Path(a["video"]).with_suffix("")) + ".accents.mp4"
        try:
            return AC.run(a["video"], out, a["items"], a.get("words"), check=bool(a.get("check_only")), auto_place=bool(a.get("auto_place")), replace_caption=bool(a.get("replace_caption")))
        except AC.NoLegalPlace as e:
            return {"error": str(e), "report": e.report}
    if name == "plan_cuts":
        from . import rhythm as RH
        w = a["words"]; total = a.get("total") or w[-1]["end"] + 0.3
        res = {"cuts": RH.propose(w, total, a.get("hook_seconds", 6.0), a.get("hook_every", 1.5), a.get("body_every", 3.0), a.get("max_shot", 4.0))}
        if a.get("video"):
            ex = RH.detect_cuts(a["video"])
            if a.get("changes"):
                res["visual_changes"] = RH.detect_changes(a["video"]); ex = sorted(set(ex) | set(res["visual_changes"]))
            res.update(existing_cuts=ex, warnings=RH.check(ex, total, w, a.get("max_shot", 4.0)))
        return res
    if name == "analyze_video":
        from . import analyze
        return analyze.analyze(a["video"])
    if name == "list_parameters":
        from . import params
        return params.REEL_PARAMS
    if name == "get_job":
        j = JOBS.get(a["job_id"])
        return {k: v for k, v in (j or {"error": "unknown job"}).items() if k != "trace"}
    if name == "qa_check":
        return api.qa(a["video"], max_seconds=a.get("max_seconds", 90), transcript=a.get("transcript"))
    if name == "transcribe":
        return api.transcribe(a["video"], a.get("lang", "ar"), a.get("model", "small"))
    if name == "voiceover":
        return api.tts_say(a["text"], a.get("output"), a.get("voice", "egypt-male"), a.get("rate", "+0%"))
    if name == "find_stock":
        return api.stock_search(a["query"], a.get("prefer", "image")) or {"found": False}
    if name == "list_styles":
        return api.styles()
    if name == "preview_styles":
        return api.preview_styles(a.get("output"), a.get("text", "أهلاً بيكم في ٠١ وورلد"))
    if name == "make_thumbnail":
        return api.thumbnail(a["video"], a.get("output"), a.get("at"), a.get("title"))
    if name == "doctor":
        return api.doctor()
    raise KeyError(name)


def handle(msg):
    """Return a response dict, or None for notifications."""
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None
    try:
        if method == "initialize":
            res = {"protocolVersion": params.get("protocolVersion", PROTOCOL), "capabilities": {"tools": {"listChanged": False}},
                   "serverInfo": {"name": "01world-montage", "version": __version__},
                   "instructions": "Create Arabic reels and story videos. Call doctor first if unsure. Paths are on the machine running this server."}
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": TOOLS}
        elif method == "tools/call":
            try:
                out = call_tool(params["name"], dict(params.get("arguments") or {}))
                res = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2, default=str)}], "isError": False}
            except KeyError as e:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool {e}"}}
            except Exception as e:
                res = {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}
        elif method in ("resources/list", "prompts/list"):
            res = {method.split("/")[0]: []}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": res}
    except Exception as e:  # pragma: no cover
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}


def serve_stdio():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception as e:
            print(f"mcp: skipped a line that is not valid JSON ({type(e).__name__})", file=sys.stderr)
            continue
        msgs = msg if isinstance(msg, list) else [msg]
        outs = [r for r in (handle(m) for m in msgs) if r]
        if outs:
            sys.stdout.write(json.dumps(outs if isinstance(msg, list) else outs[0], ensure_ascii=False) + "\n")
            sys.stdout.flush()


def serve_http(port, host="127.0.0.1"):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    token = os.environ.get("O1M_MCP_TOKEN")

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
            self._send(200, {"name": "01world-montage", "mcp": "POST /mcp", "version": __version__})

        def do_POST(self):
            if token and self.headers.get("Authorization") != f"Bearer {token}":
                return self._send(401, {"error": "unauthorized"})
            n = int(self.headers.get("Content-Length", 0))
            try:
                msg = json.loads(self.rfile.read(n) or b"{}")
            except Exception as e:
                print(f"mcp: bad JSON body ({type(e).__name__})", file=sys.stderr)
                return self._send(400, {"error": "bad json"})
            msgs = msg if isinstance(msg, list) else [msg]
            outs = [r for r in (handle(m) for m in msgs) if r]
            if not outs:
                return self._send(202, b"", "text/plain")
            self._send(200, outs if isinstance(msg, list) else outs[0])

    print(f"01world-montage MCP on http://{host}:{port}/mcp", file=sys.stderr, flush=True)
    ThreadingHTTPServer((host, port), H).serve_forever()


def serve(http_port=None, host="127.0.0.1"):
    serve_http(http_port, host) if http_port else serve_stdio()
