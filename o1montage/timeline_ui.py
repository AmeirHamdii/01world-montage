"""Timeline editor glue (M1): the M0 timeline document behind the local editor page.

One document and its undo history live inside the editor server process. The page talks to it
through small JSON calls (see `webui.py` and `timeline.html`). Every edit the page can ask for is
a named operation of the M0 engine (`o1montage.timeline`), so the page can never change the
document in a way the engine has not checked and cannot leave a half-finished edit behind.

Nothing here runs unless the editor server is started: no command imports it and no default changes.
"""
from __future__ import annotations

import os
import re
import threading
from pathlib import Path

from . import timeline as T
from .common import has_audio, media_duration

_VERSION = re.compile(r"\.v\d{8}-\d{6}(-\d+)?\.o1t\.json$")

KINDS = {".mp4": "video", ".mov": "video", ".mkv": "video", ".webm": "video", ".m4v": "video", ".avi": "video",
         ".mp3": "audio", ".wav": "audio", ".m4a": "audio", ".aac": "audio", ".flac": "audio", ".ogg": "audio",
         ".png": "image", ".jpg": "image", ".jpeg": "image", ".webp": "image", ".bmp": "image"}

# Edits the page may ask for. Anything else is refused, so a typo in the page cannot reach the engine.
OPS = ("add_media", "add_track", "set_track", "add_clip", "split", "delete", "move", "set_speed",
       "trim", "roll", "slip", "slide", "add_marker", "link", "unlink", "set_clip_audio", "set_clip_fx", "set_keyframe", "del_keyframe", "set_transition", "set_chroma", "apply_motion_preset", "set_mask", "set_grade", "set_curve", "set_wheels", "set_secondary", "set_transfer")


def work_root(work=None) -> Path:
    return Path(work) if work else Path(os.environ.get("O1M_WORK", Path.home() / "01world-montage-projects"))


def safe_media(path, work=None) -> Path:
    """A file the editor is allowed to read: inside the work folder or the home folder, and a real file."""
    p = Path(str(path)).expanduser().resolve()
    roots = [work_root(work).resolve(), Path.home().resolve()]
    if not any(p == r or str(p).startswith(str(r) + os.sep) for r in roots):
        raise PermissionError("file outside the project folder and the home folder")
    if not p.is_file():
        raise FileNotFoundError(f"no such file: {p}")
    return p


def probe(path, work=None) -> dict:
    """Kind and length of a media file, read from the file itself (never trusted from the page)."""
    p = safe_media(path, work)
    kind = KINDS.get(p.suffix.lower())
    if kind is None:
        raise ValueError(f"unsupported file type {p.suffix!r}")
    dur = 0.0
    audio = False
    if kind != "image":
        try:
            dur = round(float(media_duration(p)), 3)
        except Exception:
            dur = 0.0
        try:
            audio = bool(has_audio(p))
        except Exception:
            audio = False
    return {"path": str(p), "kind": kind, "dur": dur, "audio": audio, "name": p.name}


def saved(work=None) -> list:
    """Timelines already on disk, newest first, with whether a newer autosave is waiting."""
    d = work_root(work) / "timelines"
    if not d.is_dir():
        return []
    out = []
    for p in sorted(d.glob("*.o1t.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        if ".autosave." in p.name or _VERSION.match(p.name):
            continue
        name = p.name[: -len(".o1t.json")]
        a = d / f"{name}.autosave.o1t.json"
        out.append({"name": name, "saved": int(p.stat().st_mtime),
                    "recovery": bool(a.is_file() and a.stat().st_mtime > p.stat().st_mtime),
                    "versions": len(list(d.glob(f"{name}.v*.o1t.json")))})
    return out


class Studio:
    """The open timeline for one editor server: document, undo history, name, autosave."""

    def __init__(self, work=None, autosave_seconds=20.0):
        self.work = work_root(work)
        self.lock = threading.RLock()
        self.sess = T.Session()
        self.name = None
        self.recovery = None          # a newer autosave found when opening, offered to the page
        self._last_save = 0.0
        self.autosave_seconds = autosave_seconds

    # ---- reading ----

    def state(self) -> dict:
        with self.lock:
            doc = self.sess.doc
            return {"name": self.name, "doc": doc, "duration": round(T.duration(doc), 3),
                    "can_undo": self.sess.can_undo(), "can_redo": self.sess.can_redo(),
                    "dirty": bool(self.sess.dirty), "history": self.sess.history()[-8:],
                    "snap": [round(x, 3) for x in T.snap_points(doc)],
                    "recovery": self.recovery is not None,
                    "doubles": T.audio_doubles(doc),
                    "saved": saved(self.work)}

    def snap(self, t, tol=0.1, skip=()) -> float:
        with self.lock:
            return round(T.snap(self.sess.doc, float(t), float(tol), tuple(skip)), 3)

    # ---- editing ----

    def op(self, name, a=None) -> dict:
        a = a or {}
        if name not in OPS:
            raise ValueError(f"unknown operation {name!r}")
        with self.lock:
            fn = getattr(self, "_" + name)
            made = self.sess.do(fn, a, label=name)
            self._maybe_autosave()
            out = self.state()
            out["made"] = made
            return out

    # each handler takes the document and the request arguments, and returns what it created

    def _add_media(self, doc, a):
        info = probe(a.get("path"), self.work)
        return {"id": T.add_media(doc, info["path"], info["kind"], info["dur"]), **info}

    def _add_track(self, doc, a):
        return T.add_track(doc, a.get("kind") or "video")

    def _set_track(self, doc, a):
        kw = {k: a[k] for k in ("locked", "muted", "name", "gain", "role", "duck") if k in a}
        if not kw:
            raise T.TimelineError("nothing to change")
        return T.set_track(doc, a["tid"], **kw)

    def _add_clip(self, doc, a):
        t_out = a.get("t_out")
        return T.add_clip(doc, a["track"], a["media"], _f(a["start"]), _f(a.get("t_in", 0.0)),
                          None if t_out in (None, "") else _f(t_out), _f(a.get("speed", 1.0)),
                          a.get("mode") or "overwrite")

    def _split(self, doc, a):
        return T.split(doc, a["cid"], _f(a["t"]))

    def _delete(self, doc, a):
        return T.delete(doc, a["cid"], bool(a.get("ripple")))

    def _move(self, doc, a):
        return T.move(doc, a["cid"], _f(a["start"]), a.get("track") or None)

    def _set_speed(self, doc, a):
        return T.set_speed(doc, a["cid"], _f(a["speed"]))

    def _trim(self, doc, a):
        return T.trim(doc, a["cid"], a["edge"], _f(a["t"]), a.get("mode") or "normal")

    def _roll(self, doc, a):
        return T.roll(doc, a["left"], a["right"], _f(a["t"]))

    def _slip(self, doc, a):
        return T.slip(doc, a["cid"], _f(a["delta"]))

    def _slide(self, doc, a):
        return T.slide(doc, a["cid"], _f(a["delta"]))

    def _set_clip_audio(self, doc, a):
        return T.set_clip_audio(doc, a["cid"], a.get("gain"), a.get("fade_in"), a.get("fade_out"))

    def _set_clip_fx(self, doc, a):
        return T.set_clip_fx(doc, a["cid"], a.get("eq"), a.get("denoise"))

    def _set_transfer(self, doc, a):
        return T.set_transfer(doc, a["cid"], a.get("kind") or None)

    def _set_secondary(self, doc, a):
        return T.set_secondary(doc, a["cid"], a.get("band") or None, a.get("hue", 0.0), a.get("saturation", 0.0),
                               a.get("intensity", 0.0), a.get("strength", 100.0))

    def _set_wheels(self, doc, a):
        vals = {k: a[k] for k in a if k.startswith(("lift_", "gain_", "gamma_"))}
        return T.set_wheels(doc, a["cid"], **vals)

    def _set_curve(self, doc, a):
        vals = {k: a[k] for k in ("shadows", "mid", "high") if k in a}
        return T.set_curve(doc, a["cid"], **vals)

    def _set_grade(self, doc, a):
        vals = {k: a[k] for k in ("brightness", "contrast", "saturation", "warmth") if k in a}
        return T.set_grade(doc, a["cid"], **vals)

    def _set_mask(self, doc, a):
        return T.set_mask(doc, a["cid"], a.get("shape"), a.get("feather", 0.05), a.get("invert", False))

    def _apply_motion_preset(self, doc, a):
        return T.apply_motion_preset(doc, a["cid"], a["name"])

    def _set_chroma(self, doc, a):
        return T.set_chroma(doc, a["cid"], bool(a.get("on")), a.get("color", "green"),
                            a.get("similarity", 0.12), a.get("blend", 0.05))

    def _set_transition(self, doc, a):
        return T.set_transition(doc, a["cid"], a.get("kind"), a.get("dur", 0.0))

    def _set_keyframe(self, doc, a):
        return T.set_keyframe(doc, a["cid"], a["prop"], a["t"], a["value"])

    def _del_keyframe(self, doc, a):
        return T.del_keyframe(doc, a["cid"], a["prop"], a.get("t"))

    def _link(self, doc, a):
        return T.link(doc, a["cid"], a["other"])

    def _unlink(self, doc, a):
        return T.unlink(doc, a["cid"])

    def _add_marker(self, doc, a):
        return T.add_marker(doc, _f(a["t"]), a.get("label") or "", a.get("color") or "coral")

    # ---- edit from the transcript (M2) ----

    def _replace(self, doc, new):
        doc.clear()
        doc.update(new)
        return None

    def load_transcript(self, words_path, media_path, drop=(), reviewed=False, settings=None) -> dict:
        """Rebuild the timeline from a words file: the kept words become the picture, in order."""
        from . import transcript as TR
        from .common import media_duration
        t = TR.load(safe_media(words_path, self.work))
        media = safe_media(media_path, self.work)
        try:
            dur = float(media_duration(media))
        except Exception:
            dur = 0.0
        st = settings or {}
        doc = TR.document(t["words"], media, drop, int(st.get("w", 1080)), int(st.get("h", 1920)),
                          float(st.get("fps", 30)), dur)
        with self.lock:
            self.sess.do(self._replace, doc, label="transcript")
            self._maybe_autosave()
            srt_path = str(TR.write_reviewed_srt(t["words"], media, drop)) if reviewed else None
            out = self.state()
            out.update({"words": t["words"], "rtl": t["rtl"], "text": TR.text(t["words"], drop),
                        "spans": TR.spans(t["words"], drop), "srt": srt_path,
                        "needs_review": [] if reviewed else TR.unsure(t["words"], drop)})
            return out

    # ---- history ----

    def undo(self) -> dict:
        with self.lock:
            label = self.sess.undo()
            self._maybe_autosave()
            return {"undone": label, **self.state()}

    def redo(self) -> dict:
        with self.lock:
            label = self.sess.redo()
            self._maybe_autosave()
            return {"redone": label, **self.state()}

    # ---- files ----

    def new(self, w=1080, h=1920, fps=30) -> dict:
        with self.lock:
            self.sess = T.Session(T.new(int(w), int(h), float(fps)))
            self.name, self.recovery = None, None
            return self.state()

    def save(self, name=None) -> dict:
        with self.lock:
            name = name or self.name or "untitled"
            info = T.save(name, self.sess.doc, self.work)
            self.name, self.recovery = info["name"], None
            self.sess.dirty = False
            return {"saved_to": info["path"], **self.state()}

    def open(self, name) -> dict:
        with self.lock:
            doc = T.load(name, self.work)
            self.sess = T.Session(doc)
            self.name = T._slug(name)
            rec = T.recover(self.name, self.work)
            self.recovery = rec if rec is not None else None
            return self.state()

    def take_recovery(self) -> dict:
        with self.lock:
            if self.recovery is None:
                raise ValueError("no newer autosave for this timeline")
            self.sess = T.Session(self.recovery)
            self.recovery = None
            self.sess.dirty = True
            return self.state()

    def versions(self) -> list:
        with self.lock:
            return T.versions(self.name, self.work) if self.name else []

    def restore(self, version_file) -> dict:
        with self.lock:
            if not self.name:
                raise ValueError("open a timeline first")
            self.sess = T.Session(T.restore_version(self.name, version_file, self.work))
            self.sess.dirty = True
            return self.state()

    def _maybe_autosave(self):
        """Write the recovery copy of a named timeline at most every `autosave_seconds`, so a crash
        never loses more than that. An unnamed timeline has nowhere to go yet."""
        if not self.name:
            return
        import time
        now = time.time()
        if now - self._last_save < self.autosave_seconds:
            return
        self._last_save = now
        try:
            T.autosave(self.name, self.sess.doc, self.work)
        except Exception:
            pass  # a failed autosave must never break an edit


def _f(v) -> float:
    return float(v)
