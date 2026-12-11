"""Optional translation: nothing is downloaded until the user asks, and they are told the size first.

The engine is argostranslate, which is free and runs offline once its language models are on the machine. The
package and the model are never shipped with the editor: the first time someone asks for a translation, the size is
worked out and shown, and only after a yes does a background download start while the editor keeps working.
"""
from __future__ import annotations

import importlib.util
import json
import os
import threading
import time
import urllib.request

PAIR = ("ar", "en")
PYPI_JSON = "https://pypi.org/pypi/argostranslate/json"
ARGOS_INDEX = "https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json"
LABELS = {"ar": "العربية", "en": "الإنجليزية"}

_state = {"downloading": False, "done": False, "error": "", "stage": "", "bytes": None}
_thread = None
_fake = lambda: os.environ.get("O1M_TRANSLATE_FAKE") == "1"


def fake() -> bool:
    """A stand-in engine, used only by the check script so the flow can be tested without a 200 MB download."""
    return _fake()


def installed() -> bool:
    if fake():
        return _state["done"]
    return importlib.util.find_spec("argostranslate") is not None


def model_ready() -> bool:
    if fake():
        return _state["done"]
    if not installed():
        return False
    try:
        import argostranslate.package as pkg
        have = {(p.from_code, p.to_code) for p in pkg.get_installed_packages()}
        return PAIR in have
    except Exception:
        return False


def human(n) -> str:
    if not n:
        return "غير معروف"
    return f"{n / 1e6:.0f} ميجا" if n < 1e9 else f"{n / 1e9:.1f} جيجا"


def _pypi_bytes() -> int:
    with urllib.request.urlopen(PYPI_JSON, timeout=20) as r:
        data = json.loads(r.read().decode())
    files = data["urls"] if data.get("urls") else data["releases"][data["info"]["version"]]
    return sum(int(f.get("size") or 0) for f in files)


def _model_bytes(from_code: str, to_code: str) -> int:
    """The index does not carry sizes, so the size is read from the model file's own headers without taking the body."""
    with urllib.request.urlopen(ARGOS_INDEX, timeout=20) as r:
        idx = json.loads(r.read().decode())
    for row in idx:
        if row.get("from_code") == from_code and row.get("to_code") == to_code:
            for link in row.get("links") or []:
                if not link.startswith("http"):
                    continue
                req = urllib.request.Request(link, headers={"User-Agent": "01world-montage/1.0"})
                with urllib.request.urlopen(req, timeout=25) as f:
                    n = int(f.headers.get("Content-Length") or 0)
                    f.close()          # headers are enough; the body is not downloaded
                if n:
                    return n
    return 0


def size(from_code: str = PAIR[0], to_code: str = PAIR[1]) -> dict:
    """What the first translation would cost to download, in bytes and in words. Nothing is downloaded here."""
    if fake():
        if _state["done"]:
            return {"bytes": 0, "label": "متاحة أوفلاين", "package": 0, "model": 0}
        return {"bytes": 210_000_000, "label": human(210_000_000), "package": 5_000_000, "model": 205_000_000}
    if model_ready():
        return {"bytes": 0, "label": "متاحة أوفلاين", "package": 0, "model": 0}
    try:
        p = 0 if installed() else _pypi_bytes()
    except Exception:
        p = 0
    try:
        m = _model_bytes(from_code, to_code)
    except Exception:
        m = 0
    total = p + m
    return {"bytes": total, "label": human(total), "package": p, "model": m}


def status() -> dict:
    return {"pair": list(PAIR), "labels": [LABELS[PAIR[0]], LABELS[PAIR[1]]],
            "installed": installed(), "model": model_ready(), "downloading": _state["downloading"],
            "done": _state["done"], "stage": _state["stage"], "error": _state["error"], "fake": fake()}


def _install_package():
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "argostranslate"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-400:] or "pip install failed")


def _install_model(from_code: str, to_code: str):
    import argostranslate.package as pkg
    pkg.update_package_index()
    for p in pkg.get_available_packages():
        if p.from_code == from_code and p.to_code == to_code:
            pkg.install_from_path(p.download())
            return
    raise RuntimeError(f"no model for {from_code}->{to_code}")


def start(from_code: str = PAIR[0], to_code: str = PAIR[1]) -> dict:
    """Begin the background download. Callers must show the size and get a yes first."""
    global _thread
    if model_ready():
        return status()
    if _state["downloading"]:
        return status()
    _state.update({"downloading": True, "done": False, "error": "", "stage": "بيحمّل"})

    def work():
        try:
            if fake():
                for i in range(4):
                    time.sleep(0.15)
                    _state["stage"] = f"بيحمّل {int((i + 1) * 25)}%"
                _state["done"] = True
            else:
                if not installed():
                    _install_package()
                _state["stage"] = "بيحمّل الموديل"
                _install_model(from_code, to_code)
                _state["done"] = True
            _state["stage"] = "خلص"
        except Exception as e:
            _state["error"] = f"{type(e).__name__}: {e}"
        finally:
            _state["downloading"] = False

    _thread = threading.Thread(target=work, daemon=True)
    _thread.start()
    return status()


def wait(timeout: float = 60.0) -> bool:
    t = _thread
    if t:
        t.join(timeout)
        return not t.is_alive()
    return True


def translate(texts: list[str], to_code: str = PAIR[1]) -> list[str]:
    """Translate a list of lines. Only works once the model is on the machine; never downloads by itself."""
    if not texts:
        return []
    if not model_ready():
        raise RuntimeError("الترجمة مش متحمّلة لسه")
    if fake():
        return [f"[{LABELS.get(to_code, to_code)}] {t}" for t in texts]
    import argostranslate.translate as tr
    return [tr.translate(t, PAIR[0], to_code) for t in texts]
