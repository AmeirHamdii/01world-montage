"""Edit from the transcript (M2): a reviewed words file becomes the timeline's cuts and captions.

A transcript is the list of words speech recognition produced (`[{w, start, end}]`, the same file the
caption gate writes as `<output>.review.words.json`). Removing a word here removes its time from the
picture, and the kept words become the caption text, so the picture and the words can never disagree.

Pure functions: nothing runs unless the editor server asks. No existing command uses this and no
default changes.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import timeline as T

PAD = 0.04          # seconds kept around a word so a cut never clips the first or last sound
JOIN_GAP = 0.16     # words closer than this stay in one piece of picture
LOW_CONF = 0.55     # below this the word is shown as unsure and must be read before export


def load(path) -> dict:
    """Read a words file. Accepts {w|word, start, end} and an optional confidence in `conf`/`confidence`."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("words") or raw.get("segments") or []
    out = []
    for i, w in enumerate(raw):
        text = str(w.get("w", w.get("word", "")) or "").strip()
        if not text:
            continue
        try:
            a, b = float(w["start"]), float(w["end"])
        except Exception:
            continue
        if b <= a:
            continue
        conf = w.get("conf", w.get("confidence"))
        out.append({"i": len(out), "w": text, "start": a, "end": b,
                    "conf": None if conf is None else float(conf)})
    if not out:
        raise ValueError("no usable words in this file")
    out.sort(key=lambda x: (x["start"], x["end"]))
    for n, w in enumerate(out):
        w["i"] = n
    return {"words": out, "rtl": _rtl(" ".join(w["w"] for w in out))}


def _rtl(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f" for ch in text)


def kept(words, drop=()) -> list:
    d = {int(x) for x in drop or ()}
    return [w for w in words if int(w["i"]) not in d]


def spans(words, drop=(), pad: float = PAD, join_gap: float = JOIN_GAP) -> list:
    """The picture to keep: one (start, end) per run of kept words, padded and joined when close."""
    out = []
    for w in kept(words, drop):
        a, b = max(0.0, w["start"] - pad), w["end"] + pad
        if out and a - out[-1][1] <= join_gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in out]


def text(words, drop=()) -> str:
    """The caption text of what is kept, in reading order."""
    parts = [w["w"] for w in kept(words, drop)]
    s = ""
    for p in parts:
        s = p if not s else s + " " + p
    return s


def srt(words, drop=(), max_words: int = 7, max_chars: int = 42) -> str:
    """A reviewed SRT built from the kept words, the same shape the caption pipeline reads."""
    lines, cur = [], []
    for w in kept(words, drop):
        cur.append(w)
        joined = " ".join(x["w"] for x in cur)
        gap = w["end"] - cur[-2]["end"] if len(cur) > 1 else 0.0
        if len(cur) >= max_words or len(joined) >= max_chars or gap > 0.6 or re.search(r"[.!?؟،,]$", w["w"]):
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    out = []
    for n, group in enumerate(lines, 1):
        a, b = group[0]["start"], group[-1]["end"]
        out.append(f"{n}\n{_ts(a)} --> {_ts(b)}\n{' '.join(x['w'] for x in group)}\n")
    return "\n".join(out)


def _ts(t: float) -> str:
    t = max(0.0, float(t))
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")


def unsure(words, drop=(), threshold: float = LOW_CONF) -> list:
    """Kept words whose recognition confidence is below the threshold, or unknown when the file has none."""
    return [{"i": w["i"], "w": w["w"], "conf": w["conf"]} for w in kept(words, drop)
            if w["conf"] is not None and w["conf"] < threshold]


def document(words, media_path, drop=(), w: int = 1080, h: int = 1920, fps: float = 30.0,
             dur: float | None = None, speed: float = 1.0) -> dict:
    """A timeline document whose V1 is exactly the kept speech, in order, with a gap where words were cut."""
    doc = T.new(int(w), int(h), float(fps))
    doc["tracks"] = [{"id": "V1", "kind": "video", "name": "V1", "locked": False, "muted": False},
                     {"id": "A1", "kind": "audio", "name": "A1", "locked": False, "muted": False}]
    mid = T.add_media(doc, str(media_path), "video", float(dur or 0.0))
    at = 0.0
    for a, b in spans(words, drop):
        T.add_clip(doc, "V1", mid, at, a, b, mode="place")
        T.add_clip(doc, "A1", mid, at, a, b, mode="place")
        at += b - a
    return doc


def write_reviewed_srt(words, media_path, drop=()) -> Path:
    """Write `<media stem>.reviewed.srt` next to the media and return it. This is the file the caption
    pipeline is given as reviewed text; it is written only when a person has confirmed the words."""
    p = Path(media_path)
    out = p.with_name(p.stem + ".reviewed.srt")
    out.write_text(srt(words, drop), encoding="utf-8")
    return out
