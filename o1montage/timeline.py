"""Timeline document (M0 of the editor plan): a multi-track edit decision model with undo/redo, autosave and crash recovery.

Pure data and pure functions. No rendering, no UI. Nothing here runs unless a caller imports it, so existing features are unchanged.

Document (schema 2), all times in seconds:
  settings: {"w", "h", "fps", "colorspace"}
  media:    {id: {"path", "kind": "video"|"audio"|"image", "dur"}}
  tracks:   [{"id", "kind": "video"|"audio", "name", "locked", "muted"}]
  clips:    [{"id", "track", "media", "start", "in", "out", "speed", "link"}]   start = position on the timeline
  markers:  [{"id", "t", "label", "color"}]
A clip covers [start, start + (out - in) / speed) on the timeline. Clips on one track never overlap.
"""
from __future__ import annotations
import copy, json, os, re, time
from pathlib import Path

SCHEMA = 2
EPS = 1e-6
SPEED_MIN, SPEED_MAX = 0.1, 8.0
HISTORY_LIMIT = 200
MAX_BYTES = 8_000_000


class TimelineError(ValueError):
    pass


def new(w=1080, h=1920, fps=30, colorspace="sdr") -> dict:
    if w < 16 or h < 16 or not (1 <= fps <= 240):
        raise TimelineError("bad settings")
    return {"schema": SCHEMA, "settings": {"w": int(w), "h": int(h), "fps": float(fps), "colorspace": colorspace},
            "media": {}, "tracks": [{"id": "V1", "kind": "video", "name": "V1", "locked": False, "muted": False, "gain": 0.0, "role": None, "duck": 0.0},
                                    {"id": "A1", "kind": "audio", "name": "A1", "locked": False, "muted": False, "gain": 0.0, "role": None, "duck": 0.0}],
            "clips": [], "markers": [], "seq": 0}


def _id(doc, prefix):
    doc["seq"] += 1
    return f"{prefix}{doc['seq']}"


def clip_of(doc, cid):
    """The clip with this id; raises when it is not on the timeline."""
    return _clip(doc, cid)


def clip_len(c) -> float:
    return (c["out"] - c["in"]) / c["speed"]


def clip_end(c) -> float:
    return c["start"] + clip_len(c)


def duration(doc) -> float:
    return max((clip_end(c) for c in doc["clips"]), default=0.0)


def _track(doc, tid):
    for t in doc["tracks"]:
        if t["id"] == tid:
            return t
    raise TimelineError(f"no track {tid!r}")


def _clip(doc, cid):
    for c in doc["clips"]:
        if c["id"] == cid:
            return c
    raise TimelineError(f"no clip {cid!r}")


def on_track(doc, tid):
    return sorted((c for c in doc["clips"] if c["track"] == tid), key=lambda c: c["start"])


def linked(doc, cid):
    """The clip and everything linked to it: an audio clip follows its picture, and the other way round."""
    c = _clip(doc, cid)
    g = c.get("link")
    return [c] if not g else [o for o in doc["clips"] if o.get("link") == g]


def link(doc, cid, other):
    """Link two clips (picture and its sound) so moving, splitting or deleting one takes the other along."""
    a, b = _clip(doc, cid), _clip(doc, other)
    if a is b:
        raise TimelineError("cannot link a clip to itself")
    if abs(clip_len(a) - clip_len(b)) > 1e-3:
        raise TimelineError("linked clips must be the same length")
    group = {c["id"]: c for c in linked(doc, cid) + linked(doc, other)}
    g = _id(doc, "l")
    for c in group.values():
        c["link"] = g
    return g


def unlink(doc, cid):
    """Break the link: the clips stay where they are and move on their own from now on."""
    group = linked(doc, cid)
    for c in group:
        c["link"] = None
    return len(group)


def _unlocked(doc, tid):
    if _track(doc, tid)["locked"]:
        raise TimelineError(f"track {tid} is locked")


def check(doc) -> list:
    """Return a list of problems (empty = valid). Used after every edit and after loading a file."""
    bad = []
    ids = set()
    tracks = {t["id"] for t in doc["tracks"]}
    for c in doc["clips"]:
        if c["id"] in ids:
            bad.append(f"duplicate id {c['id']}")
        ids.add(c["id"])
        if c["track"] not in tracks:
            bad.append(f"{c['id']} on a missing track")
        if c["out"] - c["in"] <= EPS:
            bad.append(f"{c['id']} has no length")
        if not (SPEED_MIN - EPS <= c["speed"] <= SPEED_MAX + EPS):
            bad.append(f"{c['id']} speed out of range")
        if c["start"] < -EPS:
            bad.append(f"{c['id']} starts before 0")
        g = c.get("gain", 0.0)
        if not (GAIN_MIN - EPS <= g <= GAIN_MAX + EPS):
            bad.append(f"{c['id']} gain out of range")
        tr = next((x for x in doc["tracks"] if x["id"] == c["track"]), None)
        if tr is not None and not (-60.0 - EPS <= float(tr.get("duck", 0.0) or 0.0) <= EPS):
            bad.append(f"track {tr['id']} duck out of range")
        if tr is not None and tr.get("role") not in (None, "voice", "music"):
            bad.append(f"track {tr['id']} has an unknown role")
        fi, fo = c.get("fade_in", 0.0), c.get("fade_out", 0.0)
        if fi < -EPS or fo < -EPS:
            bad.append(f"{c['id']} has a negative fade")
        elif fi + fo > clip_len(c) + 1e-4:
            bad.append(f"{c['id']} fades are longer than the clip")
        for prop, pts in (c.get("kf") or {}).items():
            if prop not in KF_PROPS:
                bad.append(f"{c['id']} animates {prop}")
            for t, v in pts:
                if t < -EPS or t > clip_len(c) + 1e-3:
                    bad.append(f"{c['id']} keyframe outside the clip")
        if c.get("transfer") not in (None, *TRANSFERS):
            bad.append(f"{c['id']} has an unknown transfer")
        sec = c.get("secondary") or {}
        if sec:
            if sec.get("band") not in SECONDARY_BANDS:
                bad.append(f"{c['id']} has an unknown secondary band")
            for k, (lo, hi) in {"hue": (-180.0, 180.0), "saturation": (-1.0, 1.0), "intensity": (-1.0, 1.0),
                                "strength": (0.0, 100.0)}.items():
                if not (lo - EPS <= float(sec.get(k, 0)) <= hi + EPS):
                    bad.append(f"{c['id']} secondary {k} is out of range")
        wh = c.get("wheels") or {}
        for what, chans in wh.items():
            if what not in WHEEL_RANGES:
                bad.append(f"{c['id']} has an unknown wheel {what}")
                continue
            lo, hi = WHEEL_RANGES[what]
            for ch, v in chans.items():
                if ch not in ("r", "g", "b") or not (lo - EPS <= float(v) <= hi + EPS):
                    bad.append(f"{c['id']} bad wheel {what}/{ch}")
        cv = c.get("curve") or {}
        for k, v in cv.items():
            if k not in CURVE_DEFAULTS or not (0.0 - EPS <= float(v) <= 1.0 + EPS):
                bad.append(f"{c['id']} bad curve handle {k}")
        gr = c.get("grade") or {}
        for k, v in gr.items():
            if k not in GRADE_RANGES:
                bad.append(f"{c['id']} has an unknown grade control")
                continue
            lo, hi = GRADE_RANGES[k]
            if not (lo - EPS <= float(v) <= hi + EPS):
                bad.append(f"{c['id']} {k} is out of range")
        mk = c.get("mask") or {}
        if mk:
            if mk.get("shape") not in MASK_SHAPES:
                bad.append(f"{c['id']} has an unknown mask shape")
            if not (0.0 - EPS <= float(mk.get("feather", 0)) <= 0.5 + EPS):
                bad.append(f"{c['id']} mask feather is out of range")
        ch = c.get("chroma") or {}
        if ch:
            if ch.get("color") not in CHROMA_COLORS:
                bad.append(f"{c['id']} has an unknown chroma colour")
            if not (0.01 - EPS <= float(ch.get("similarity", 0)) <= 0.6 + EPS):
                bad.append(f"{c['id']} chroma similarity is out of range")
            if not (0.0 - EPS <= float(ch.get("blend", 0)) <= 0.4 + EPS):
                bad.append(f"{c['id']} chroma softness is out of range")
        x = c.get("xfade") or {}
        if x:
            if x.get("type") not in XFADE_KINDS:
                bad.append(f"{c['id']} has an unknown transition")
            if not (EPS < float(x.get("dur", 0) or 0) <= clip_len(c) / 2 + 1e-6):
                bad.append(f"{c['id']} transition length is out of range")
        for band, v in (c.get("eq") or {}).items():
            if band not in EQ_BANDS or not (-24.0 - EPS <= float(v) <= 24.0 + EPS):
                bad.append(f"{c['id']} bad EQ {band}")
        m = doc["media"].get(c["media"])
        if m is None:
            bad.append(f"{c['id']} media missing")
        elif c["in"] < -EPS or (m.get("dur") and c["out"] > m["dur"] + 1e-3):
            bad.append(f"{c['id']} outside its media")
    for t in doc["tracks"]:
        cl = on_track(doc, t["id"])
        for a, b in zip(cl, cl[1:]):
            if clip_end(a) > b["start"] + 1e-4:
                bad.append(f"overlap on {t['id']}: {a['id']} and {b['id']}")
    return bad


# ---- edit operations: each takes the doc, changes it, returns what it made (or None) ----

def add_media(doc, path, kind, dur=0.0) -> str:
    if kind not in ("video", "audio", "image"):
        raise TimelineError("bad media kind")
    mid = _id(doc, "m")
    doc["media"][mid] = {"path": str(path), "kind": kind, "dur": float(dur)}
    return mid


def add_track(doc, kind) -> str:
    if kind not in ("video", "audio"):
        raise TimelineError("bad track kind")
    n = sum(1 for t in doc["tracks"] if t["kind"] == kind) + 1
    tid = f"{'V' if kind == 'video' else 'A'}{n}"
    doc["tracks"].append({"id": tid, "kind": kind, "name": tid, "locked": False, "muted": False, "gain": 0.0,
                          "role": None, "duck": 0.0})
    return tid


def set_track(doc, tid, **kw):
    t = _track(doc, tid)
    for k, v in kw.items():
        if k not in ("locked", "muted", "name", "gain", "role", "duck"):
            raise TimelineError(f"cannot set {k}")
        if k == "gain":
            v = _gain(v)
        elif k == "duck":
            v = float(v)
            if not (-60.0 <= v <= 0.0):
                raise TimelineError("ducking is between -60 and 0 dB")
        elif k == "role":
            if v not in (None, "voice", "music"):
                raise TimelineError("a track role is voice, music or nothing")
        t[k] = v


def _free(doc, tid, a, b, skip=()):
    return all(c["id"] in skip or clip_end(c) <= a + EPS or c["start"] >= b - EPS for c in on_track(doc, tid))


def add_clip(doc, track, media, start, t_in=0.0, t_out=None, speed=1.0, mode="overwrite") -> str:
    """mode: 'insert' pushes later clips right, 'overwrite' cuts away what is under it, 'place' fails if the spot is taken."""
    _unlocked(doc, track)
    m = doc["media"].get(media)
    if m is None:
        raise TimelineError(f"no media {media!r}")
    if _track(doc, track)["kind"] == "audio" and m["kind"] == "image":
        raise TimelineError("an image cannot go on an audio track")
    t_out = m["dur"] if t_out is None else t_out
    if not (SPEED_MIN <= speed <= SPEED_MAX):
        raise TimelineError("speed out of range")
    if t_out - t_in <= EPS or t_in < 0 or (m["dur"] and t_out > m["dur"] + 1e-3) or start < 0:
        raise TimelineError("bad clip range")
    c = {"id": _id(doc, "c"), "track": track, "media": media, "start": float(start), "in": float(t_in),
         "out": float(t_out), "speed": float(speed), "link": None, "gain": 0.0, "fade_in": 0.0, "fade_out": 0.0,
         "eq": {"low": 0.0, "mid": 0.0, "high": 0.0}, "denoise": False, "kf": {}}
    a, b = c["start"], clip_end(c)
    if mode == "insert":
        for o in on_track(doc, track):
            if o["start"] + EPS < a < clip_end(o) - EPS:
                _split_at(doc, o, a)
        for o in on_track(doc, track):
            if o["start"] >= a - EPS:
                o["start"] += b - a
    elif mode == "overwrite":
        _carve(doc, track, a, b)
    elif mode == "place":
        if not _free(doc, track, a, b):
            raise TimelineError("spot is taken")
    else:
        raise TimelineError("bad mode")
    doc["clips"].append(c)
    return c["id"]


def _carve(doc, track, a, b):
    """Remove the span [a, b) from a track: shorten, split or delete what is there."""
    for o in list(on_track(doc, track)):
        s, e = o["start"], clip_end(o)
        if e <= a + EPS or s >= b - EPS:
            continue
        if s >= a - EPS and e <= b + EPS:
            doc["clips"].remove(o)
        elif s < a - EPS and e > b + EPS:
            right = _split_at(doc, o, a)
            _trim_head(right, b)
        elif s < a - EPS:
            _trim_tail(o, a)
        else:
            _trim_head(o, b)


def _trim_tail(c, t):
    c["out"] = c["in"] + (t - c["start"]) * c["speed"]


def _trim_head(c, t):
    c["in"] += (t - c["start"]) * c["speed"]
    c["start"] = t


def _split_at(doc, c, t):
    if not (c["start"] + EPS < t < clip_end(c) - EPS):
        raise TimelineError("split point is outside the clip")
    r = dict(c)
    r["id"] = _id(doc, "c")
    r["start"] = t
    r["in"] = c["in"] + (t - c["start"]) * c["speed"]
    c["out"] = r["in"]
    doc["clips"].append(r)
    return r


def split(doc, cid, t) -> str:
    """Split at t. A linked partner is split at the same time and the two halves are linked in pairs."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    partners = [o for o in linked(doc, cid) if o["id"] != cid]
    made = _split_at(doc, c, t)
    if not partners:
        return made["id"]
    right = [made]
    for p in partners:
        _unlocked(doc, p["track"])
        if p["start"] + EPS < t < clip_end(p) - EPS:
            right.append(_split_at(doc, p, t))
    gl, gr = _id(doc, "l"), _id(doc, "l")
    for o in [c] + partners:
        o["link"] = gl
    for o in right:
        o["link"] = gr
    return made["id"]


def delete(doc, cid, ripple=False):
    """Delete a clip, and anything linked to it."""
    c = _clip(doc, cid)
    group = linked(doc, cid)
    for o in group:
        _unlocked(doc, o["track"])
    a, b = c["start"], clip_end(c)
    for o in group:
        doc["clips"].remove(o)
    if ripple:
        for o in on_track(doc, c["track"]):
            if o["start"] >= b - EPS:
                o["start"] -= b - a


def move(doc, cid, start, track=None):
    """Move a clip. Anything linked to it moves by the same amount, so picture and sound stay in step."""
    c = _clip(doc, cid)
    track = track or c["track"]
    group = linked(doc, cid)
    for o in group:
        _unlocked(doc, o["track"])
    _unlocked(doc, track)
    delta = float(start) - c["start"]
    if start < 0:
        raise TimelineError("start before 0")
    if _track(doc, track)["kind"] != _track(doc, c["track"])["kind"]:
        raise TimelineError("cannot move between video and audio tracks")
    ids = tuple(o["id"] for o in group)
    targets = []
    for o in group:
        t = track if o is c else o["track"]
        s = o["start"] + delta
        if s < -EPS:
            raise TimelineError("start before 0")
        if not _free(doc, t, s, s + clip_len(o), skip=ids):
            raise TimelineError("spot is taken")
        targets.append((o, t, s))
    for o, t, s in targets:
        o["start"], o["track"] = s, t


def set_speed(doc, cid, speed):
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if not (SPEED_MIN <= speed <= SPEED_MAX):
        raise TimelineError("speed out of range")
    old = c["speed"]
    c["speed"] = float(speed)
    if not _free(doc, c["track"], c["start"], clip_end(c), skip=(cid,)):
        c["speed"] = old
        raise TimelineError("slower clip would hit the next one")


def trim(doc, cid, edge, t, mode="normal"):
    """Trim one edge to timeline time t. mode: 'normal' (gap stays) or 'ripple' (later clips follow the change)."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    m = doc["media"][c["media"]]
    if edge not in ("head", "tail") or mode not in ("normal", "ripple"):
        raise TimelineError("bad trim")
    others = [o for o in on_track(doc, c["track"]) if o is not c]
    if edge == "tail":
        if t - c["start"] <= EPS:
            raise TimelineError("trim would remove the clip")
        new_out = c["in"] + (t - c["start"]) * c["speed"]
        if m["dur"] and new_out > m["dur"] + 1e-3:
            raise TimelineError("past the end of the media")
        old_end, old_out = clip_end(c), c["out"]
        c["out"] = new_out
        if mode == "ripple":
            for o in others:
                if o["start"] >= old_end - EPS:
                    o["start"] += clip_end(c) - old_end
        elif not _free(doc, c["track"], c["start"], clip_end(c), skip=(cid,)):
            c["out"] = old_out
            raise TimelineError("trim would hit the next clip")
    else:
        if clip_end(c) - t <= EPS:
            raise TimelineError("trim would remove the clip")
        d = (t - c["start"]) * c["speed"]
        if c["in"] + d < -EPS:
            raise TimelineError("before the start of the media")
        old_start, old_in = c["start"], c["in"]
        c["in"] += d
        if mode == "ripple":
            delta = -d / c["speed"]  # the clip keeps its start; what follows moves by the change in length
            for o in others:
                if o["start"] > old_start + EPS:
                    o["start"] += delta
        else:
            c["start"] = t
            if not _free(doc, c["track"], c["start"], clip_end(c), skip=(cid,)):
                c["start"], c["in"] = old_start, old_in
                raise TimelineError("trim would hit the previous clip")


def roll(doc, left_id, right_id, t):
    """Move the cut between two touching clips to t. The total length does not change."""
    a, b = _clip(doc, left_id), _clip(doc, right_id)
    if a["track"] != b["track"] or abs(clip_end(a) - b["start"]) > 1e-4:
        raise TimelineError("clips must touch on the same track")
    _unlocked(doc, a["track"])
    ma = doc["media"][a["media"]]
    na_out = a["in"] + (t - a["start"]) * a["speed"]
    nb_in = b["in"] + (t - b["start"]) * b["speed"]
    if t - a["start"] <= EPS or clip_end(b) - t <= EPS:
        raise TimelineError("roll would remove a clip")
    if (ma["dur"] and na_out > ma["dur"] + 1e-3) or nb_in < -EPS:
        raise TimelineError("not enough media to roll")
    a["out"], b["in"], b["start"] = na_out, nb_in, float(t)


def slip(doc, cid, delta):
    """Change which part of the source a clip shows, without moving it or changing its length."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    m = doc["media"][c["media"]]
    d = delta * c["speed"]
    if c["in"] + d < -EPS or (m["dur"] and c["out"] + d > m["dur"] + 1e-3):
        raise TimelineError("not enough media to slip")
    c["in"] += d
    c["out"] += d


def slide(doc, cid, delta):
    """Move a clip along the timeline; its neighbours (touching on both sides) get shorter or longer."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    cl = on_track(doc, c["track"])
    i = cl.index(c)
    left = cl[i - 1] if i > 0 and abs(clip_end(cl[i - 1]) - c["start"]) < 1e-4 else None
    right = cl[i + 1] if i + 1 < len(cl) and abs(clip_end(c) - cl[i + 1]["start"]) < 1e-4 else None
    if left is None or right is None:
        raise TimelineError("slide needs a touching clip on both sides")
    ml = doc["media"][left["media"]]
    l_out = left["out"] + delta * left["speed"]
    r_in = right["in"] + delta * right["speed"]
    if l_out - left["in"] <= EPS or clip_end(right) - (c["start"] + delta + clip_len(c)) <= EPS:
        raise TimelineError("slide would remove a clip")
    if (ml["dur"] and l_out > ml["dur"] + 1e-3) or r_in < -EPS:
        raise TimelineError("not enough media to slide")
    left["out"], right["in"] = l_out, r_in
    c["start"] += delta
    right["start"] += delta


GAIN_MIN, GAIN_MAX = -60.0, 24.0


def _gain(v) -> float:
    v = float(v)
    if not (GAIN_MIN <= v <= GAIN_MAX):
        raise TimelineError(f"gain must be between {GAIN_MIN:g} and {GAIN_MAX:g} dB")
    return v


def set_clip_audio(doc, cid, gain=None, fade_in=None, fade_out=None):
    """Level and fades of one clip. The fades are in timeline seconds and cannot overlap each other."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    g = c.get("gain", 0.0) if gain is None else _gain(gain)
    fi = c.get("fade_in", 0.0) if fade_in is None else float(fade_in)
    fo = c.get("fade_out", 0.0) if fade_out is None else float(fade_out)
    if fi < 0 or fo < 0:
        raise TimelineError("a fade cannot be negative")
    if fi + fo > clip_len(c) + 1e-6:
        raise TimelineError("the fades are longer than the clip")
    c["gain"], c["fade_in"], c["fade_out"] = g, fi, fo


EQ_BANDS = ("low", "mid", "high")


def set_clip_fx(doc, cid, eq=None, denoise=None):
    """Three-band tone control (dB, 0 = untouched) and the noise reducer, per clip."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if eq is not None:
        cur = dict(c.get("eq") or {})
        for k, v in dict(eq).items():
            if k not in EQ_BANDS:
                raise TimelineError(f"no band called {k!r}")
            v = float(v)
            if not (-24.0 <= v <= 24.0):
                raise TimelineError("an EQ band must be between -24 and 24 dB")
            cur[k] = v
        c["eq"] = {b: float(cur.get(b, 0.0)) for b in EQ_BANDS}
    if denoise is not None:
        c["denoise"] = bool(denoise)
    return c["id"]


TRANSFERS = ("slog3",)


def set_transfer(doc, cid, kind=None):
    """Convert a log shot to Rec.709 on the clip. kind=None clears it. Only S-Log3 is defined so far."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if kind is None:
        c.pop("transfer", None)
        return c["id"]
    if kind not in TRANSFERS:
        raise TimelineError(f"no transfer called {kind!r}")
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can be converted")
    c["transfer"] = kind
    return c["id"]


SECONDARY_BANDS = ("reds", "yellows", "greens", "cyans", "blues", "magentas", "all")
_SECONDARY_FLAG = {"reds": "r", "yellows": "y", "greens": "g", "cyans": "c", "blues": "b", "magentas": "m", "all": "a"}


def set_secondary(doc, cid, band=None, hue=0.0, saturation=0.0, intensity=0.0, strength=100.0):
    """Correct one colour band only: shift its hue, its saturation or its brightness. band=None clears it."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if band is None:
        c.pop("secondary", None)
        return c["id"]
    if band not in SECONDARY_BANDS:
        raise TimelineError(f"no colour band called {band!r}")
    vals = {"hue": float(hue), "saturation": float(saturation), "intensity": float(intensity), "strength": float(strength)}
    for k, v in vals.items():
        lo, hi = ({"hue": (-180.0, 180.0), "saturation": (-1.0, 1.0), "intensity": (-1.0, 1.0), "strength": (0.0, 100.0)})[k]
        if not (lo - EPS <= v <= hi + EPS):
            raise TimelineError(f"{k} must be between {lo} and {hi}")
    if all(abs(vals[k]) < EPS for k in ("hue", "saturation", "intensity")):
        c.pop("secondary", None)
        return c["id"]
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can carry a secondary correction")
    c["secondary"] = {"band": band, **{k: round(v, 4) for k, v in vals.items()}}
    return c["id"]


WHEEL_KEYS = ("lift", "gain", "gamma")
WHEEL_RANGES = {"lift": (-0.2, 0.2), "gain": (0.6, 1.4), "gamma": (0.5, 2.0)}
WHEEL_DEFAULTS = {"lift": 0.0, "gain": 1.0, "gamma": 1.0}


def set_wheels(doc, cid, **values):
    """Lift, gain and gamma per colour channel, the way a three-way corrector works. Defaults are the identity."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can carry colour wheels")
    cur = {k: dict(v) for k, v in (c.get("wheels") or {}).items()}
    for key, val in values.items():
        try:
            what, ch = key.split("_")
        except ValueError:
            raise TimelineError(f"no wheel control called {key!r}") from None
        if what not in WHEEL_RANGES or ch not in ("r", "g", "b"):
            raise TimelineError(f"no wheel control called {key!r}")
        lo, hi = WHEEL_RANGES[what]
        v = float(val)
        if not (lo - EPS <= v <= hi + EPS):
            raise TimelineError(f"{key} must be between {lo} and {hi}")
        cur.setdefault(what, {})[ch] = round(v, 4)
    wheels = {}
    for what in WHEEL_KEYS:
        got = {ch: float(cur.get(what, {}).get(ch, WHEEL_DEFAULTS[what])) for ch in ("r", "g", "b")}
        if any(abs(got[ch] - WHEEL_DEFAULTS[what]) > EPS for ch in got):
            wheels[what] = got
    if wheels:
        c["wheels"] = wheels
    else:
        c.pop("wheels", None)
    return c["id"]


CURVE_DEFAULTS = {"shadows": 0.25, "mid": 0.5, "high": 0.75}


def set_curve(doc, cid, **values):
    """Three handles on the luma curve (shadows, mid, high). The defaults are the straight line, which means no curve."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can carry a curve")
    cur = dict(c.get("curve") or {})
    for k, v in values.items():
        if k not in CURVE_DEFAULTS:
            raise TimelineError(f"no curve handle called {k!r}")
        v = float(v)
        if not (0.0 - EPS <= v <= 1.0 + EPS):
            raise TimelineError("a curve handle is between 0 and 1")
        cur[k] = round(v, 4)
    curve = {k: float(cur.get(k, CURVE_DEFAULTS[k])) for k in CURVE_DEFAULTS}
    if curve == CURVE_DEFAULTS:
        c.pop("curve", None)
    else:
        c["curve"] = curve
    return c["id"]


GRADE_RANGES = {"brightness": (-0.5, 0.5), "contrast": (0.3, 2.5), "saturation": (0.0, 2.0), "warmth": (-1.0, 1.0)}
GRADE_DEFAULTS = {"brightness": 0.0, "contrast": 1.0, "saturation": 1.0, "warmth": 0.0}


def set_grade(doc, cid, **values):
    """A plain colour correction on the clip: brightness, contrast, saturation and warmth. Defaults leave it untouched."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can be graded")
    cur = dict(c.get("grade") or {})
    for k, v in values.items():
        if k not in GRADE_RANGES:
            raise TimelineError(f"no grade control called {k!r}")
        lo, hi = GRADE_RANGES[k]
        v = float(v)
        if not (lo - EPS <= v <= hi + EPS):
            raise TimelineError(f"{k} must be between {lo} and {hi}")
        cur[k] = round(v, 4)
    grade = {k: float(cur.get(k, GRADE_DEFAULTS[k])) for k in GRADE_RANGES}
    if grade == GRADE_DEFAULTS:
        c.pop("grade", None)
    else:
        c["grade"] = grade
    return c["id"]


MASK_SHAPES = ("circle", "pill", "rounded")


def set_mask(doc, cid, shape=None, feather=0.05, invert=False):
    """Cut the clip's picture to a simple shape drawn here (no borrowed assets). None clears it."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if shape is None:
        c.pop("mask", None)
        return c["id"]
    if shape not in MASK_SHAPES:
        raise TimelineError(f"no mask shape called {shape!r}")
    f = float(feather)
    if not (0.0 <= f <= 0.5):
        raise TimelineError("mask feather is between 0 and 0.5")
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can carry a mask")
    c["mask"] = {"shape": shape, "feather": round(f, 4), "invert": bool(invert)}
    return c["id"]


CHROMA_COLORS = {"green": "0x00FF00", "blue": "0x0000FF"}


def set_chroma(doc, cid, on=False, color="green", similarity=0.12, blend=0.05):
    """Cut a flat colour out of this clip so whatever sits on the track below shows through."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if not on:
        c.pop("chroma", None)
        return c["id"]
    if color not in CHROMA_COLORS:
        raise TimelineError(f"no chroma colour called {color!r}")
    sim, bl = float(similarity), float(blend)
    if not (0.01 <= sim <= 0.6):
        raise TimelineError("chroma similarity is between 0.01 and 0.6")
    if not (0.0 <= bl <= 0.4):
        raise TimelineError("chroma softness is between 0 and 0.4")
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("only a picture clip can be keyed")
    c["chroma"] = {"color": color, "similarity": round(sim, 4), "blend": round(bl, 4)}
    return c["id"]


XFADE_KINDS = ("dissolve",)


def audio_doubles(doc) -> list:
    """Clips that would play the same sound twice: the same media on a video track and an audio track at the same
    time. The render mixes both, so the sound comes out about 3 dB louder than the picture's own sound. A warning,
    never a block: linking the two clips is the usual fix."""
    tracks = {t["id"]: t for t in doc["tracks"]}
    out = []
    vids = [c for c in doc["clips"] if tracks.get(c["track"], {}).get("kind") == "video"]
    auds = [c for c in doc["clips"] if tracks.get(c["track"], {}).get("kind") == "audio"]
    for v in vids:
        for a in auds:
            if a["media"] != v["media"]:
                continue
            if a["start"] < clip_end(v) - EPS and clip_end(a) > v["start"] + EPS:
                out.append({"video": v["id"], "audio": a["id"], "media": v["media"],
                            "from": round(max(a["start"], v["start"]), 3),
                            "to": round(min(clip_end(a), clip_end(v)), 3)})
    return out


def xfade_pair(doc, cid):
    """The next clip this clip dissolves into, or None. It has to start exactly where this one ends, on the same track."""
    c = _clip(doc, cid)
    x = c.get("xfade") or {}
    if not x or float(x.get("dur", 0) or 0) <= 0:
        return None
    nxt = [o for o in doc["clips"] if o["track"] == c["track"] and o["id"] != c["id"]
           and abs(o["start"] - clip_end(c)) <= 1e-4]
    return nxt[0] if len(nxt) == 1 else None


def set_transition(doc, cid, kind=None, dur=0.0):
    """Dissolve out of this clip into the one right after it. None clears it. The extra frames come from the source."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if kind is None:
        c.pop("xfade", None)
        return c["id"]
    if kind not in XFADE_KINDS:
        raise TimelineError(f"unknown transition {kind!r}")
    d = float(dur)
    if d <= EPS:
        raise TimelineError("a transition needs a length")
    nxt = [o for o in doc["clips"] if o["track"] == c["track"] and o["id"] != c["id"]
           and abs(o["start"] - clip_end(c)) <= 1e-4]
    if len(nxt) != 1:
        raise TimelineError("a transition needs exactly one clip right after this one on the same track")
    if d > min(clip_len(c), clip_len(nxt[0])) / 2 + 1e-6:
        raise TimelineError("a transition is at most half of the shorter clip")
    m = doc["media"].get(c["media"]) or {}
    need = c["out"] + d * float(c.get("speed", 1.0))
    if m.get("kind") != "video":
        raise TimelineError("only a video clip can carry a transition")
    if m.get("dur") and need > float(m["dur"]) + 1e-3:
        raise TimelineError("the source has no frames left for the extra seconds of a transition")
    c["xfade"] = {"type": kind, "dur": round(d, 4)}
    return c["id"]


# motion presets: two keyframes the user asks for, still plain keyframes afterwards (nothing moves on its own)
MOTION_PRESETS = {
    "push_in": ("scale", 1.0, 1.12),        # a slow push towards the subject
    "push_out": ("scale", 1.12, 1.0),       # and the same pull back
    "slide_right": ("x", -60.0, 60.0),      # a drift across the frame
    "slide_up": ("y", 50.0, -50.0),
}


def apply_motion_preset(doc, cid, name):
    """Write one of the presets as two keyframes on the clip: the head and the tail. The user can then move or delete them."""
    if name not in MOTION_PRESETS:
        raise TimelineError(f"no motion preset called {name!r}")
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    m = doc["media"].get(c["media"]) or {}
    if m.get("kind") not in ("video", "image"):
        raise TimelineError("a motion preset needs a picture clip")
    prop, a, b = MOTION_PRESETS[name]
    ln = clip_len(c)
    if ln < 0.2:
        raise TimelineError("the clip is too short for a motion preset")
    set_keyframe(doc, cid, prop, 0.0, a)
    set_keyframe(doc, cid, prop, round(ln - 0.05, 4), b)
    return c["id"]


KF_PROPS = ("scale", "x", "y")


def set_keyframe(doc, cid, prop, t, value):
    """One animation point on a clip, in clip-local seconds. The render joins the points with straight lines."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    if prop not in KF_PROPS:
        raise TimelineError(f"cannot animate {prop!r}")
    t = float(t)
    if t < -EPS or t > clip_len(c) + 1e-6:
        raise TimelineError("a keyframe sits outside the clip")
    v = float(value)
    if prop == "scale" and not (0.1 <= v <= 8.0):
        raise TimelineError("scale keyframes are between 0.1 and 8")
    if prop in ("x", "y") and not (-10000.0 <= v <= 10000.0):
        raise TimelineError("a position keyframe is out of range")
    kf = dict(c.get("kf") or {})
    pts = [p for p in kf.get(prop, []) if abs(p[0] - t) > 1e-6]
    pts.append([round(t, 4), v])
    kf[prop] = sorted(pts, key=lambda p: p[0])
    c["kf"] = kf
    return c["id"]


def del_keyframe(doc, cid, prop, t=None):
    """Drop one keyframe at t, or every keyframe of that property when t is None."""
    c = _clip(doc, cid)
    _unlocked(doc, c["track"])
    kf = dict(c.get("kf") or {})
    if prop not in KF_PROPS:
        raise TimelineError(f"no animation called {prop!r}")
    if t is None:
        kf.pop(prop, None)
    else:
        kf[prop] = [p for p in kf.get(prop, []) if abs(p[0] - float(t)) > 1e-6]
        if not kf[prop]:
            kf.pop(prop, None)
    c["kf"] = kf


def add_marker(doc, t, label="", color="coral") -> str:
    if t < 0:
        raise TimelineError("marker before 0")
    mk = {"id": _id(doc, "k"), "t": float(t), "label": str(label), "color": color}
    doc["markers"].append(mk)
    doc["markers"].sort(key=lambda m: m["t"])
    return mk["id"]


def snap_points(doc, skip=()) -> list:
    """Every clip edge and marker time, for Snapping."""
    pts = {0.0}
    for c in doc["clips"]:
        if c["id"] not in skip:
            pts.add(round(c["start"], 6))
            pts.add(round(clip_end(c), 6))
    pts.update(round(m["t"], 6) for m in doc["markers"])
    return sorted(pts)


def snap(doc, t, tol=0.1, skip=()) -> float:
    best = min(snap_points(doc, skip), key=lambda p: abs(p - t))
    return best if abs(best - t) <= tol else t


# ---- undo / redo ----

class Session:
    """A document plus its undo history. Every edit goes through `do`, which checks the result and rolls back on failure,
    so a failed or invalid edit never leaves a half-changed timeline."""

    def __init__(self, doc=None):
        self.doc = doc if doc is not None else new()
        self._undo, self._redo = [], []
        self.dirty = False

    def do(self, fn, *a, label=None, **kw):
        before = copy.deepcopy(self.doc)
        try:
            r = fn(self.doc, *a, **kw)
            bad = check(self.doc)
            if bad:
                raise TimelineError("; ".join(bad[:3]))
        except Exception:
            self.doc = before
            raise
        self._undo.append((label or fn.__name__, before))
        del self._undo[:-HISTORY_LIMIT]
        self._redo.clear()
        self.dirty = True
        return r

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def undo(self):
        if not self._undo:
            return None
        label, before = self._undo.pop()
        self._redo.append((label, self.doc))
        self.doc = before
        self.dirty = True
        return label

    def redo(self):
        if not self._redo:
            return None
        label, after = self._redo.pop()
        self._undo.append((label, self.doc))
        self.doc = after
        self.dirty = True
        return label

    def history(self):
        return [l for l, _ in self._undo]


# ---- files: save, autosave, recovery, versions ----

def _root(work=None) -> Path:
    base = Path(work) if work else Path(os.environ.get("O1M_WORK", Path.home() / "01world-montage-projects"))
    d = base / "timelines"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _slug(name) -> str:
    s = re.sub(r"[^\w\- ]", "", str(name or ""), flags=re.UNICODE).strip().replace(" ", "-").strip(".-")[:80]
    if not s:
        raise TimelineError("project name is empty")
    return s


def _write(p: Path, doc: dict):
    raw = json.dumps(doc, ensure_ascii=False, indent=1)
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise TimelineError("project too large")
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(raw, encoding="utf-8")
    os.replace(tmp, p)


def save(name, doc, work=None, keep_versions=10) -> dict:
    bad = check(doc)
    if bad:
        raise TimelineError("refusing to save an invalid timeline: " + "; ".join(bad[:3]))
    d, s = _root(work), _slug(name)
    p = d / f"{s}.o1t.json"
    if p.exists():
        stamp = time.strftime("%Y%m%d-%H%M%S")
        ver, n = d / f"{s}.v{stamp}.o1t.json", 1
        while ver.exists():
            ver, n = d / f"{s}.v{stamp}-{n}.o1t.json", n + 1
        p.replace(ver)
        for old in sorted(d.glob(f"{s}.v*.o1t.json"))[:-keep_versions]:
            old.unlink()
    _write(p, doc)
    (d / f"{s}.autosave.o1t.json").unlink(missing_ok=True)
    return {"name": s, "path": str(p)}


def autosave(name, doc, work=None) -> str:
    """Write the recovery copy next to the project. Never touches the saved file."""
    p = _root(work) / f"{_slug(name)}.autosave.o1t.json"
    _write(p, doc)
    return str(p)


def _read(p: Path) -> dict:
    doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA:
        raise TimelineError(f"unsupported schema {doc.get('schema')!r}")
    bad = check(doc)
    if bad:
        raise TimelineError("file is not a valid timeline: " + "; ".join(bad[:3]))
    return doc


def load(name, work=None) -> dict:
    p = _root(work) / f"{_slug(name)}.o1t.json"
    if not p.is_file():
        raise FileNotFoundError(f"no timeline named {_slug(name)!r}")
    return _read(p)


def recover(name, work=None):
    """Return the autosaved document if it is newer than the saved file (or there is no saved file), else None.
    A damaged autosave is ignored."""
    d, s = _root(work), _slug(name)
    a, p = d / f"{s}.autosave.o1t.json", d / f"{s}.o1t.json"
    if not a.is_file() or (p.is_file() and a.stat().st_mtime <= p.stat().st_mtime):
        return None
    try:
        return _read(a)
    except Exception:
        return None


def versions(name, work=None) -> list:
    d, s = _root(work), _slug(name)
    return [p.name for p in sorted(d.glob(f"{s}.v*.o1t.json"), reverse=True)]


def restore_version(name, version_file, work=None) -> dict:
    d, s = _root(work), _slug(name)
    p = d / Path(version_file).name  # a file name only, never a path
    if not p.is_file() or not p.name.startswith(s + ".v"):
        raise FileNotFoundError("no such version")
    return _read(p)
