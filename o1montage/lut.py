"""Colour LUTs: load .cube files (3D) or use built-in looks, apply with trilinear interpolation. Optional."""
from __future__ import annotations
from pathlib import Path
import numpy as np


def load_cube(path):
    size, rows, dmin, dmax = None, [], np.zeros(3), np.ones(3)
    for ln in Path(path).read_text(errors="ignore").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or ln.startswith("TITLE"):
            continue
        if ln.startswith("LUT_3D_SIZE"):
            size = int(ln.split()[1])
        elif ln.startswith("DOMAIN_MIN"):
            dmin = np.array(ln.split()[1:4], float)
        elif ln.startswith("DOMAIN_MAX"):
            dmax = np.array(ln.split()[1:4], float)
        elif ln.startswith("LUT_1D_SIZE"):
            raise ValueError("1D LUTs are not supported, use a 3D .cube")
        elif ln[0] in "-0123456789.":
            rows.append([float(x) for x in ln.split()[:3]])
    if not size or len(rows) != size ** 3:
        raise ValueError(f"bad .cube file: expected {size}^3 rows, got {len(rows)}")
    t = np.array(rows, np.float32).reshape(size, size, size, 3)      # index [b][g][r]
    return np.clip((t - dmin) / np.maximum(dmax - dmin, 1e-6), 0, 1).astype(np.float32)


def apply_lut(frame, table, strength=1.0):
    """frame uint8 RGB (H,W,3) -> uint8, trilinear."""
    n = table.shape[0]
    f = frame.astype(np.float32) / 255.0 * (n - 1)
    i0 = np.clip(np.floor(f).astype(np.int32), 0, n - 2)
    d = f - i0
    r0, g0, b0 = i0[..., 0], i0[..., 1], i0[..., 2]
    dr, dg, db = d[..., 0:1], d[..., 1:2], d[..., 2:3]
    out = 0
    for br in (0, 1):
        for bg in (0, 1):
            for bb in (0, 1):
                w = (dr if br else 1 - dr) * (dg if bg else 1 - dg) * (db if bb else 1 - db)
                out = out + w * table[b0 + bb, g0 + bg, r0 + br]
    out = out * 255.0
    if strength < 1.0:
        out = frame.astype(np.float32) * (1 - strength) + out * strength
    return np.clip(out, 0, 255).astype(np.uint8)


def _grid(n=17):
    a = np.linspace(0, 1, n, dtype=np.float32)
    b, g, r = np.meshgrid(a, a, a, indexing="ij")
    return np.stack([r, g, b], -1)


def _builtin(name, n=17):
    t = _grid(n)
    r, g, b = t[..., 0], t[..., 1], t[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if name == "teal_orange":
        sh, hi = np.clip(1 - lum * 2, 0, 1)[..., None], np.clip(lum * 2 - 1, 0, 1)[..., None]
        t = t + sh * np.array([-0.05, 0.02, 0.07]) + hi * np.array([0.07, 0.02, -0.06])
    elif name == "warm_film":
        t = t * np.array([1.05, 1.0, 0.92]) ; t = t * 0.92 + 0.04 + (t - 0.5) * 0.08
    elif name == "cool_clean":
        t = t * np.array([0.96, 1.0, 1.05]); t = 0.5 + (t - 0.5) * 1.06
    elif name == "anime":
        # Shinkai-like: clean saturated colour, blue-violet shadows, cool bright skies, slightly lifted blacks
        sh = np.clip(1 - lum * 2.2, 0, 1)[..., None]
        sky = np.clip((b - np.maximum(r, g)) * 3.0, 0, 1)[..., None]
        t = t + sh * np.array([0.05, -0.01, 0.12])
        t = t * (1 + sky * np.array([-0.04, 0.0, 0.14])) + sky * 0.03
        l2 = (0.299 * t[..., 0] + 0.587 * t[..., 1] + 0.114 * t[..., 2])[..., None]
        t = l2 + (t - l2) * 1.45
        t = 0.5 + (t - 0.5) * 1.08 + 0.025
        t = t * np.array([0.97, 1.0, 1.07])
    elif name == "fuji":
        # Japanese film photo: lifted blacks, calm saturation, cyan-green shadows, soft highlights
        sh = np.clip(1 - lum * 2, 0, 1)[..., None]
        hi = np.clip(lum * 2 - 1, 0, 1)[..., None]
        t = t * 0.86 + 0.08
        t = t + sh * np.array([-0.05, 0.035, 0.04]) + hi * np.array([0.0, 0.012, -0.02])
        l2 = (0.299 * t[..., 0] + 0.587 * t[..., 1] + 0.114 * t[..., 2])[..., None]
        t = l2 + (t - l2) * 0.78
        t = 0.5 + (t - 0.5) * 0.97
    elif name == "mono":
        t = np.stack([lum, lum, lum], -1)
    elif name == "punch":
        t = 0.5 + (t - 0.5) * 1.18; l2 = (0.299 * t[..., 0] + 0.587 * t[..., 1] + 0.114 * t[..., 2])[..., None]; t = l2 + (t - l2) * 1.25
    else:
        raise ValueError
    return np.clip(t, 0, 1).astype(np.float32)


BUILTIN = ["teal_orange", "warm_film", "cool_clean", "mono", "punch", "anime", "fuji"]
_cache: dict = {}


def get_lut(spec):
    """spec = built-in name or path to a .cube file. Returns table or None for none/empty."""
    if spec in (None, "", "none"):
        return None
    if spec not in _cache:
        _cache[spec] = _builtin(spec) if spec in BUILTIN else load_cube(spec)
    return _cache[spec]
