"""Ask the agent: turn a plain request into an editable timeline project, not a finished video.

The request is read for a target length, a shape (vertical reel or landscape) and an order. The result is a
timeline document the editor can open, cut, retime and re-grade like any other project. Nothing is rendered.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import timeline as T

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
SHAPES = {"reel": (1080, 1920), "landscape": (1920, 1080)}


class PlanError(Exception):
    """The request could not be read into a plan."""


def parse(request: str) -> dict:
    """What the request asks for: seconds, shape, order, and whether the cuts dissolve into each other."""
    txt = (request or "").translate(AR_DIGITS)
    secs = None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:ثانية|ثواني|ث|s\b|sec)", txt)
    if m:
        secs = float(m[1])
    else:
        m = re.search(r"(\d+(?:\.\d+)?)\s*(?:دقيقة|دقايق|min)", txt)
        if m:
            secs = float(m[1]) * 60
    vertical = bool(re.search(r"ريل|ريلز|رأسي|عمودي|تيك ?توك|shorts|reel|vertical", txt, re.I))
    landscape = bool(re.search(r"يوتيوب|عرضي|أفقي|landscape|youtube|16:9", txt, re.I))
    shape = "landscape" if landscape and not vertical else "reel"
    order = "name"
    if re.search(r"عشوائي|random", txt, re.I):
        order = "random"
    dissolve = 0.0 if re.search(r"قطع|قطع مباشر|بدون انتقال|hard cut|no transition", txt, re.I) else 0.3
    if secs is None:
        secs = 30.0
    if not (1.0 <= secs <= 3600.0):
        raise PlanError("مدة غير معقولة")
    return {"seconds": secs, "shape": shape, "order": order, "dissolve": dissolve}


def named(files: list[dict], request: str) -> list[dict]:
    """The files the request calls by name, in the order the request mentions them. Empty when it names none."""
    txt = (request or "").translate(AR_DIGITS).lower()
    hits = []
    for f in files:
        stem = Path(f["path"]).stem.lower()
        full = Path(f["path"]).name.lower()
        pos = min([p for p in (txt.find(full), txt.find(stem)) if p >= 0], default=-1)
        if pos >= 0:
            hits.append((pos, f))
    return [f for _, f in sorted(hits, key=lambda h: h[0])]


def plan(files: list[dict], request: str) -> dict:
    """The cut list: which source, how much of its head, where it starts, and where the dissolves fall."""
    p = parse(request)
    usable = [f for f in files if f.get("kind") in ("video", "image") and float(f.get("dur") or 0) > 0.05]
    chosen = named(usable, request)
    if chosen:
        usable = chosen
        p["order"] = "named"
    if not usable:
        raise PlanError("مفيش ميديا صالحة في المشروع")
    if p["order"] == "named":
        pass
    elif p["order"] == "random":
        import random
        usable = list(usable)
        random.Random(len(usable)).shuffle(usable)
    else:
        usable = sorted(usable, key=lambda f: Path(f["path"]).name)
    share = round(p["seconds"] / len(usable), 3)
    cuts, t = [], 0.0
    for f in usable:
        take = min(share, float(f["dur"]))
        cuts.append({"path": f["path"], "kind": f["kind"], "start": round(t, 3), "in": 0.0, "out": round(take, 3)})
        t = round(t + take - (p["dissolve"] if f is not usable[-1] else 0.0), 3)
    return {"request": request, **p, "cuts": cuts, "duration": round(t, 3)}


def build(files: list[dict], request: str, name: str = "") -> dict:
    """The timeline document this request asks for. Editable, not rendered."""
    p = plan(files, request)
    w, h = SHAPES[p["shape"]]
    doc = T.new(w, h, 30)
    prev = None
    for cut in p["cuts"]:
        mid = T.add_media(doc, cut["path"], cut["kind"], float(next(f["dur"] for f in files if f["path"] == cut["path"])))
        cid = T.add_clip(doc, "V1", mid, cut["start"], cut["in"], cut["out"])
        if prev is not None and p["dissolve"] > 0:
            T.set_transition(doc, prev, "dissolve", p["dissolve"])
        prev = cid
    bad = T.check(doc)
    if bad:
        raise PlanError("; ".join(bad[:3]))
    return {"doc": doc, "plan": p, "name": name or f"مونتاج {int(p['seconds'])} ثانية",
            "summary": [f"{Path(c['path']).name} — من {c['start']} لـ {round(c['start'] + c['out'], 2)} ثانية" for c in p["cuts"]]}
