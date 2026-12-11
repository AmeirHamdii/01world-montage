"""Plugins: small local files in the user's own plugins folder that change a timeline.

A plugin is a .py file with NAME, DESCRIPTION and a function `apply(doc)` that edits the document and returns it
(or returns nothing and edits in place). Running one is an ordinary undoable step, and a plugin that fails leaves
the timeline exactly as it was.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import uuid
from pathlib import Path

from . import timeline as T


class PluginError(Exception):
    """The plugin is missing, broken, or produced a timeline that does not pass the checks."""


def folder(work) -> Path:
    p = Path(work) / "plugins"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _load(path: Path):
    name = "o1plugin_" + re.sub(r"\W", "_", path.stem) + "_" + uuid.uuid4().hex[:6]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def list_plugins(work) -> list[dict]:
    """Every plugin in the folder, with what it says about itself. A broken one is listed with its error, not hidden."""
    out = []
    for path in sorted(folder(work).glob("*.py")):
        row = {"id": path.stem, "name": path.stem, "description": "", "error": ""}
        try:
            mod = _load(path)
            row["name"] = str(getattr(mod, "NAME", path.stem))
            row["description"] = str(getattr(mod, "DESCRIPTION", ""))
            if not callable(getattr(mod, "apply", None)):
                row["error"] = "مفيش دالة apply"
        except Exception as e:
            row["error"] = f"{type(e).__name__}: {e}"
        out.append(row)
    return out


def run(work, plugin_id: str, doc: dict) -> dict:
    """Apply one plugin to a copy of the timeline. The caller swaps in the result, so a failure changes nothing."""
    path = folder(work) / f"{plugin_id}.py"
    if not path.is_file():
        raise PluginError(f"مفيش إضافة اسمها {plugin_id!r}")
    mod = _load(path)
    fn = getattr(mod, "apply", None)
    if not callable(fn):
        raise PluginError("الإضافة مفيهاش دالة apply")
    made = copy.deepcopy(doc)
    result = fn(made)
    out = result if isinstance(result, dict) else made
    bad = T.check(out)
    if bad:
        raise PluginError("; ".join(bad[:3]))
    return out
