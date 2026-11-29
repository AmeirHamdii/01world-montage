"""Sound-effect library for edits. Point it at any folder of wav/ogg/mp3 files: roles are found from file and folder names.
Falls back to the built-in procedural sounds when a role has no file. The repo bundles only CC0 files (assets/sfx);
sounds with stricter licences stay on your machine and are passed with --sfx-dir."""
from __future__ import annotations
import re
from pathlib import Path
import numpy as np
from . import audio as A

ROLES = {   # role -> (filename/folder keywords, max seconds, built-in fallback key)
    "whoosh": (r"whoosh|swoosh|swish|laser|highdown", 1.2, "whoosh"),
    "pop": (r"pop|click|tick|rollover|mouseclick", 0.35, "pop"),
    "thump": (r"thump|impact|boom|bong|doorclose|hit", 1.0, "impact"),
    "riser": (r"riser|highup|buildup|build-up", 1.6, "riser"),
    "stinger": (r"jingle|stinger|logo|reveal", 2.5, "ding"),
}
EXT = {".wav", ".ogg", ".mp3", ".flac", ".m4a"}
BUNDLED = Path(__file__).resolve().parent.parent / "assets" / "sfx"


def scan(folder):
    """Return {role: [paths]} sorted by name (deterministic). Missing roles are simply absent."""
    out = {r: [] for r in ROLES}
    if folder and Path(folder).is_dir():
        for p in sorted(Path(folder).rglob("*")):
            if p.suffix.lower() in EXT:
                key = re.sub(r"kenney-[a-z-]+", "", (p.parent.name + "/" + p.name).lower())   # pack names (impact-sounds) must not decide the role
                for role, (kw, _, _) in ROLES.items():
                    if re.search(kw, key):
                        out[role].append(p); break
    return out


class SfxBank:
    def __init__(self, folder=None):
        self.files = scan(folder if folder is not None else BUNDLED)
        self._cache, self._n = {}, {r: 0 for r in ROLES}

    def get(self, role):
        """Next sound for the role (round robin so picks vary), as a stereo array. Built-in sound if no file."""
        _, mx, fb = ROLES[role]
        fs = self.files.get(role) or []
        if not fs:
            return A.to_stereo(A.get_sfx(fb)), f"builtin:{fb}"
        p = fs[self._n[role] % len(fs)]; self._n[role] += 1
        if p not in self._cache:
            a = A.to_stereo(A.load_audio(p, mono=False))[: int(mx * A.SR)].copy()
            fade = min(len(a), int(0.05 * A.SR)); a[-fade:] *= np.linspace(1, 0, fade)[:, None]
            self._cache[p] = a
        return self._cache[p], p.name

    def used(self):
        return {r: len(f) for r, f in self.files.items()}
