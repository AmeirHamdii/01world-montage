"""Optional translation: nothing is downloaded until the user asks, and they are told the real size first.

The engine is CTranslate2 plus sentencepiece, which are small, free and run offline. The language model is the free
Argos Arabic-to-English model. Neither the engine nor the model ships with the editor: the first time someone asks
for a translation, the real size is worked out and shown, and only after a yes does a background download start
while the editor keeps working. The model is a zip of a CTranslate2 model plus a sentencepiece model; the stanza
tokenizer inside it is not needed, because captions are already split into short lines.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

PAIR = ("ar", "en")
LABELS = {"ar": "العربية", "en": "الإنجليزية"}
PYPI_JSON = "https://pypi.org/pypi/{name}/json"
ARGOS_INDEX = "https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json"
ENGINE = ("ctranslate2", "sentencepiece")
UA = {"User-Agent": "01world-montage/1.0"}

_state = {"downloading": False, "done": False, "error": "", "stage": "", "bytes": None}
_thread = None
_work = {"dir": None}
_engine = {}


def set_work(path):
    """Where the model is kept. The caller sets this once, next to the projects, never inside the repo."""
    _work["dir"] = Path(path)


def models_dir() -> Path:
    base = _work["dir"] or Path.home() / ".01world-montage"
    d = Path(base) / "models" / f"{PAIR[0]}_{PAIR[1]}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fake() -> bool:
    """A stand-in for the download only, used by the check script. The size shown is always the real one."""
    return os.environ.get("O1M_TRANSLATE_FAKE") == "1"


def installed() -> bool:
    if fake():
        return _state["done"]
    return all(importlib.util.find_spec(m) is not None for m in ENGINE)


def model_ready() -> bool:
    if fake():
        return _state["done"]
    return (models_dir() / "model" / "model.bin").is_file() and (models_dir() / "sentencepiece.model").is_file()


def human(n) -> str:
    if not n:
        return "غير معروف"
    return f"{n / 1e6:.0f} ميجا" if n < 1e9 else f"{n / 1e9:.1f} جيجا"


def _platform_tags() -> tuple:
    import sys
    major, minor = sys.version_info[:2]
    if sys.platform.startswith("win"):
        plat = "win_amd64"
    elif sys.platform == "darwin":
        plat = "macosx"
    else:
        plat = "manylinux"
    return plat, f"cp{major}{minor}", f"cp{major}", "abi3", "py3"


def _wheel_bytes(name: str) -> int:
    """The size of the one wheel this machine would actually take, not every build on the page."""
    with urllib.request.urlopen(urllib.request.Request(PYPI_JSON.format(name=name), headers=UA), timeout=20) as r:
        data = json.loads(r.read().decode())
    files = data["urls"] if data.get("urls") else data["releases"][data["info"]["version"]]
    plat, cp, cp_major, abi3, py3 = _platform_tags()
    best = 0
    for f in files:
        fn = f.get("filename") or ""
        if not fn.endswith(".whl") or plat not in fn:
            continue
        tag = fn.split("-")[2] if len(fn.split("-")) > 2 else ""
        if not any(tag.startswith(x) for x in (cp, cp_major, abi3, py3)):
            continue
        best = max(best, int(f.get("size") or 0))
    if not best:   # nothing matched the platform: fall back to the smallest published build
        wheels = [int(f.get("size") or 0) for f in files if (f.get("filename") or "").endswith(".whl")]
        best = min([w for w in wheels if w] or [0])
    return best


def _engine_bytes() -> int:
    return sum(_wheel_bytes(n) for n in ENGINE)


def _model_link(from_code: str, to_code: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(ARGOS_INDEX, headers=UA), timeout=20) as r:
        idx = json.loads(r.read().decode())
    for row in idx:
        if row.get("from_code") == from_code and row.get("to_code") == to_code:
            for link in row.get("links") or []:
                if link.startswith("http"):
                    return link
    return ""


def _model_bytes(from_code: str, to_code: str) -> int:
    """The index carries no sizes, so the size is read from the model file's headers without taking the body."""
    link = _model_link(from_code, to_code)
    if not link:
        return 0
    with urllib.request.urlopen(urllib.request.Request(link, headers=UA), timeout=25) as f:
        n = int(f.headers.get("Content-Length") or 0)
        f.close()
    return n


def size(from_code: str = PAIR[0], to_code: str = PAIR[1]) -> dict:
    """What the first translation would cost to download. Nothing is downloaded here."""
    if model_ready():
        return {"bytes": 0, "label": "متاحة أوفلاين", "engine": 0, "model": 0}
    try:
        e = 0 if installed() else _engine_bytes()
    except Exception:
        e = 0
    try:
        m = _model_bytes(from_code, to_code)
    except Exception:
        m = 0
    total = e + m
    return {"bytes": total, "label": human(total), "engine": e, "model": m}


def status() -> dict:
    return {"pair": list(PAIR), "labels": [LABELS[PAIR[0]], LABELS[PAIR[1]]],
            "installed": installed(), "model": model_ready(), "downloading": _state["downloading"],
            "done": _state["done"], "stage": _state["stage"], "error": _state["error"], "fake": fake()}


def _install_engine():
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *ENGINE], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-400:] or "pip install failed")


def _download_model(from_code: str, to_code: str):
    link = _model_link(from_code, to_code)
    if not link:
        raise RuntimeError(f"no model for {from_code}->{to_code}")
    with urllib.request.urlopen(urllib.request.Request(link, headers=UA), timeout=120) as r:
        blob = r.read()
    d = models_dir()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        z.extractall(d)
    # the package unzips into a folder of its own; lift the parts we need to the top
    inner = d / f"{from_code}_{to_code}"
    if inner.is_dir():
        for part in inner.iterdir():
            target = d / part.name
            if not target.exists():
                part.rename(target)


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
            else:
                if not installed():
                    _state["stage"] = "بيحمّل المحرّك"
                    _install_engine()
                _state["stage"] = "بيحمّل الموديل"
                _download_model(from_code, to_code)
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


def _load():
    if "sp" in _engine:
        return _engine["sp"], _engine["tr"]
    import ctranslate2 as ct
    import sentencepiece as spm
    d = models_dir()
    sp = spm.SentencePieceProcessor(model_file=str(d / "sentencepiece.model"))
    tr = ct.Translator(str(d / "model"), device="cpu")
    _engine.update({"sp": sp, "tr": tr})
    return sp, tr


def translate(texts: list[str], to_code: str = PAIR[1]) -> list[str]:
    """Translate a list of lines, one line at a time. Only works once the model is on the machine; never downloads."""
    texts = [str(t) for t in (texts or [])]
    if not texts:
        return []
    if not model_ready():
        raise RuntimeError("الترجمة مش متحمّلة لسه")
    if fake():
        return [f"[{LABELS.get(to_code, to_code)}] {t}" for t in texts]
    sp, tr = _load()
    out = []
    for line in texts:
        if not line.strip():
            out.append("")
            continue
        tokens = sp.encode(line, out_type=str)
        res = tr.translate_batch([tokens], beam_size=2, max_decoding_length=128)[0]
        out.append(sp.decode(res.hypotheses[0]).strip())
    return out
