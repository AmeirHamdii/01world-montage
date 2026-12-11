"""Brand kits and look templates: the colours and handle of a brand, plus looks saved from one clip and reused on others.

A look is only the colour work of a clip (grade, wheels, curve, transfer, secondary, chroma, mask). Timing is not
part of it, so applying a look never moves a clip. Nothing here runs unless the user presses a button, and a project
that never saves a look behaves exactly as before.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import timeline as T

LOOK_KEYS = ("grade", "wheels", "curve", "transfer", "secondary", "chroma", "mask")

DEFAULT_KIT = "01 World"
BRAND_COLORS = {"petrol": "#0E3A43", "sand": "#F7F2E7", "coral": "#FF8A70", "mint": "#8FD6C4"}


class BrandError(Exception):
    """The kit or the look asked for is not there."""


def _file(work) -> Path:
    return Path(work) / "brand.json"


def _read(work) -> dict:
    p = _file(work)
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _write(work, data: dict) -> dict:
    p = _file(work)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def kits(work) -> dict:
    """Every kit, with the built-in brand kit always present so the app is never empty."""
    data = _read(work)
    data.setdefault("kits", {})
    data["kits"].setdefault(DEFAULT_KIT, {"colors": dict(BRAND_COLORS), "handle": "@01worldagency", "looks": {}})
    return data["kits"]


def kit(name: str, work) -> dict:
    all_kits = kits(work)
    if name not in all_kits:
        raise BrandError(f"مفيش هوية اسمها {name!r}")
    return all_kits[name]


def save_kit(name: str, work, colors: dict | None = None, handle: str | None = None) -> dict:
    data = _read(work)
    data.setdefault("kits", {})
    k = data["kits"].setdefault(name, {"colors": {}, "handle": "", "looks": {}})
    if colors:
        k["colors"].update({str(a): str(b) for a, b in colors.items()})
    if handle is not None:
        k["handle"] = str(handle)
    k.setdefault("looks", {})
    _write(work, data)
    return k


def grab(doc: dict, cid) -> dict:
    """The colour work of one clip, as a look that can be stored and applied elsewhere."""
    c = T.clip_of(doc, cid)
    look = {}
    for k in LOOK_KEYS:
        if c.get(k) not in (None, {}, ""):
            look[k] = json.loads(json.dumps(c[k]))
    return look


def apply(doc: dict, cid, look: dict) -> dict:
    """Put a look on a clip. Keys the look does not carry are cleared, so the result is the look and nothing else."""
    c = T.clip_of(doc, cid)
    T._unlocked(doc, c["track"])
    for k in LOOK_KEYS:
        if k in (look or {}) and look[k] not in (None, {}, ""):
            c[k] = json.loads(json.dumps(look[k]))
        else:
            c.pop(k, None)
    return c["id"]


def save_look(name: str, work, look: dict, kit_name: str = DEFAULT_KIT) -> dict:
    data = _read(work)
    data.setdefault("kits", {})
    data["kits"].setdefault(kit_name, {"colors": dict(BRAND_COLORS), "handle": "@01worldagency", "looks": {}})
    data["kits"][kit_name].setdefault("looks", {})[name] = {
        "look": look or {}, "saved": time.strftime("%Y-%m-%d %H:%M")}
    _write(work, data)
    return data["kits"][kit_name]["looks"][name]


def look(name: str, work, kit_name: str = DEFAULT_KIT) -> dict:
    k = kit(kit_name, work)
    if name not in (k.get("looks") or {}):
        raise BrandError(f"مفيش قالب اسمه {name!r}")
    return k["looks"][name]["look"]


def delete_look(name: str, work, kit_name: str = DEFAULT_KIT) -> bool:
    data = _read(work)
    looks = ((data.get("kits") or {}).get(kit_name) or {}).get("looks") or {}
    if name not in looks:
        return False
    del looks[name]
    _write(work, data)
    return True
