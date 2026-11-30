"""Project files: save and reopen the editor state (settings, source paths, per-shot edits).

A project is one small JSON file: {"schema": 1, "name", "saved", "state": {...}}. Nothing is rendered or copied, media stays where it is.
Writes are atomic (temp file then rename) and the previous version is kept as NAME.json.bak, so a crash never loses a project.
"""
from __future__ import annotations
import json, os, re, time
from pathlib import Path

SCHEMA = 1
MAX_BYTES = 2_000_000


def root(work=None) -> Path:
    base = Path(work) if work else Path(os.environ.get("O1M_WORK", Path.home() / "01world-montage-projects"))
    d = base / "projects"
    d.mkdir(parents=True, exist_ok=True)
    return d


def slug(name: str) -> str:
    """Keep letters of any script (Arabic included), digits, space, dash, underscore. Never a path."""
    s = re.sub(r"[^\w\- ]", "", str(name or ""), flags=re.UNICODE).strip().replace(" ", "-")
    s = s.strip(".-")[:80]
    if not s:
        raise ValueError("project name is empty")
    return s


def save(name: str, state: dict, work=None) -> dict:
    if not isinstance(state, dict):
        raise ValueError("state must be an object")
    raw = json.dumps({"schema": SCHEMA, "name": str(name), "saved": time.strftime("%Y-%m-%dT%H:%M:%S"), "state": state}, ensure_ascii=False, indent=1)
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise ValueError("project too large")
    p = root(work) / f"{slug(name)}.json"
    if p.exists():
        p.replace(p.with_suffix(".json.bak"))
    tmp = p.with_suffix(".tmp")
    tmp.write_text(raw, encoding="utf-8")
    tmp.replace(p)
    return {"name": slug(name), "path": str(p), "bytes": p.stat().st_size}


def load(name: str, work=None) -> dict:
    p = root(work) / f"{slug(name)}.json"
    if not p.is_file():
        raise FileNotFoundError(f"no project named {slug(name)!r}")
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("schema") != SCHEMA:
        raise ValueError(f"unsupported project schema {d.get('schema')!r}")
    return d


def listing(work=None) -> list:
    out = []
    for p in sorted(root(work).glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            out.append({"name": p.stem, "title": d.get("name", p.stem), "saved": d.get("saved"), "mode": (d.get("state") or {}).get("mode")})
        except Exception:
            out.append({"name": p.stem, "title": p.stem, "saved": None, "broken": True})
    return out


def delete(name: str, work=None) -> bool:
    p = root(work) / f"{slug(name)}.json"
    if not p.is_file():
        return False
    p.unlink()
    return True
