"""Small software 3D: extruded Arabic text and rotating solids. No GPU, no extra dependencies."""
from __future__ import annotations
import numpy as np
import cv2
from .textfx import render_word


def extrude_text(txt, size, yaw=0.0, pitch=0.0, depth=26, front=(255, 255, 255), side=(11, 79, 92),
                 font_name="NotoKufiArabic-Black.ttf", edge=(7, 28, 34)):
    """Return RGBA of text extruded in depth, rotated by yaw/pitch (degrees, small angles look best)."""
    m = render_word(txt, font_name, size, fill=(255, 255, 255), pad=int(size * 0.5 + depth))
    a = m[..., 3]
    h, w = a.shape
    steps = max(4, int(depth))
    dxy = (np.sin(np.radians(yaw)) * depth * 0.9 * -1, np.sin(np.radians(pitch)) * depth * 0.9)
    canvas = np.zeros((h, w, 4), np.uint8)
    for i in range(steps, 0, -1):
        k = i / steps
        M = np.float32([[1, 0, dxy[0] * k], [0, 1, dxy[1] * k]])
        mask = cv2.warpAffine(a, M, (w, h))
        shade = np.array(side, np.float32) * (0.55 + 0.45 * (1 - k))
        layer = np.zeros((h, w, 4), np.uint8)
        layer[..., :3] = shade.astype(np.uint8)
        layer[..., 3] = mask
        _over(canvas, layer)
    # bright rim then front face
    front_l = np.zeros((h, w, 4), np.uint8)
    front_l[..., :3] = np.array(front, np.uint8)
    front_l[..., 3] = a
    grad = np.linspace(1.0, 0.82, h, dtype=np.float32)[:, None, None]
    front_l[..., :3] = (front_l[..., :3] * grad).astype(np.uint8)
    _over(canvas, front_l)
    # perspective: shrink the far side
    sx = float(np.sin(np.radians(yaw)))
    sy = float(np.sin(np.radians(pitch)))
    k = 0.10
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[0 + max(sx, 0) * 0 + abs(sx) * k * w * (1 if sx > 0 else 0), 0 + max(sx, 0) * k * h],
                      [w - abs(sx) * k * w * (1 if sx < 0 else 0), 0 + max(-sx, 0) * k * h],
                      [w - abs(sx) * k * w * (1 if sx < 0 else 0), h - max(-sx, 0) * k * h],
                      [0 + abs(sx) * k * w * (1 if sx > 0 else 0), h - max(sx, 0) * k * h]])
    dst[:, 1] += sy * k * h * np.array([1, 1, -1, -1])
    Mp = cv2.getPerspectiveTransform(src, dst.astype(np.float32))
    out = cv2.warpPerspective(canvas, Mp, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    return _crop(out)


def _over(dst, src):
    sa = src[..., 3:4].astype(np.float32) / 255
    da = dst[..., 3:4].astype(np.float32) / 255
    oa = sa + da * (1 - sa)
    oc = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[..., :3] = oc.astype(np.uint8)
    dst[..., 3] = (oa[..., 0] * 255).astype(np.uint8)


def _crop(rgba, pad=4):
    ys, xs = np.where(rgba[..., 3] > 8)
    if len(xs) == 0:
        return rgba
    return rgba[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]


# ------------------------------------------------------------------ solids
def _rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def cube_mesh():
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return v, f


def torus_mesh(R=1.0, r=0.38, n=28, m=14):
    v, f = [], []
    for i in range(n):
        for j in range(m):
            a, b = 2 * np.pi * i / n, 2 * np.pi * j / m
            v.append([(R + r * np.cos(b)) * np.cos(a), (R + r * np.cos(b)) * np.sin(a), r * np.sin(b)])
    for i in range(n):
        for j in range(m):
            f.append([i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m])
    return np.array(v), f


def octa_mesh():
    v = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    return v, f


MESHES = {"cube": cube_mesh, "torus": torus_mesh, "octa": octa_mesh}


def draw_solid(img, mesh="cube", cx=None, cy=None, scale=300, rot=(0.5, 0.8, 0.2), color=(127, 227, 196),
               edge=(7, 28, 34), wire=True, light=(0.4, -0.6, 0.7)):
    """Draw a flat-shaded solid onto an RGB frame (in place) using the painter's algorithm."""
    H, W = img.shape[:2]
    cx = W / 2 if cx is None else cx
    cy = H / 2 if cy is None else cy
    v, faces = MESHES[mesh]()
    R = _rot(*rot)
    vr = v @ R.T
    cam = 5.0
    z = vr[:, 2] + cam
    proj = np.stack([cx + vr[:, 0] * scale * cam / z, cy + vr[:, 1] * scale * cam / z], 1)
    L = np.array(light) / np.linalg.norm(light)
    order = sorted(range(len(faces)), key=lambda i: -np.mean(vr[faces[i], 2]))
    for i in order:
        fi = faces[i]
        p0, p1, p2 = vr[fi[0]], vr[fi[1]], vr[fi[2]]
        n = np.cross(p1 - p0, p2 - p0)
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        n = n / nn
        if n[2] > 0 and mesh in ("cube", "octa"):
            continue  # back face culled for convex solids
        shade = 0.35 + 0.65 * abs(float(n @ L))
        col = tuple(int(c * shade) for c in color)
        pts = proj[fi].astype(np.int32)
        cv2.fillConvexPoly(img, pts, col, lineType=cv2.LINE_AA)
        if wire:
            cv2.polylines(img, [pts], True, edge, 2 if mesh != "torus" else 1, cv2.LINE_AA)
    return img
