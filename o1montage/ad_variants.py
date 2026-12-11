"""The ad-variants lab: one timeline, ten ad cuts of it, each with a name, plus a comparison chart.

A variant is a copy of the timeline with three things changed: how much of the head it keeps, how far the
picture is pushed in, and how warm the grade is. The original timeline is never touched, and nothing is
rendered until the user asks for it.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from . import timeline as T

# length in seconds, zoom factor, warmth added to every picture clip
COMBOS = [
    (5.0, 1.00, 0.0), (5.0, 1.10, 0.15), (5.0, 1.18, -0.10),
    (8.0, 1.00, 0.15), (8.0, 1.10, -0.10), (8.0, 1.18, 0.0),
    (12.0, 1.00, -0.10), (12.0, 1.10, 0.0), (12.0, 1.18, 0.15),
    (15.0, 1.00, 0.0),
]

LABELS = {1.0: "زي المشروع", 1.1: "تكبير ١٠٪", 1.18: "تكبير ١٨٪"}
WARM = {0.0: "متوازن", 0.15: "دافئ", -0.10: "بارد"}


def name_for(i: int, secs: float, zoom: float, warm: float) -> str:
    return f"نسخة {i:02d} · {secs:g}ث · {LABELS.get(zoom, f'تكبير {zoom}')} · {WARM.get(warm, warm)}"


def plan(doc: dict, n: int = 10) -> list[dict]:
    """The list of variants, worked out from the timeline's own length."""
    total = T.duration(doc)
    out = []
    for i, (secs, zoom, warm) in enumerate(COMBOS[:max(1, int(n))], start=1):
        out.append({"i": i, "name": name_for(i, secs, zoom, warm),
                    "secs": min(secs, round(total, 3)), "zoom": zoom, "warm": warm})
    return out


def build(doc: dict, v: dict) -> dict:
    """One variant as its own timeline: head kept, picture pushed in, warmth added. The original is untouched."""
    d = copy.deepcopy(doc)
    keep = float(v["secs"])
    for c in list(d["clips"]):
        if c["start"] >= keep:
            d["clips"].remove(c)
            continue
        end = T.clip_end(c)
        if end > keep:
            over = end - keep
            c["out"] = max(c["in"] + 0.05, c["out"] - over * float(c["speed"]))
    for c in d["clips"]:
        m = d["media"].get(c["media"]) or {}
        if m.get("kind") not in ("video", "image"):
            continue
        g = dict(c.get("grade") or {"brightness": 0.0, "contrast": 1.0, "saturation": 1.0, "warmth": 0.0})
        g["warmth"] = max(-1.0, min(1.0, round(float(g.get("warmth", 0.0)) + float(v["warm"]), 4)))
        c["grade"] = {k: float(g[k]) for k in ("brightness", "contrast", "saturation", "warmth")}
        if abs(float(v["zoom"]) - 1.0) > 1e-6:
            c["kf"] = dict(c.get("kf") or {})
            c["kf"]["scale"] = [[0.0, 1.0], [round(max(0.1, T.clip_len(c) - 0.05), 3), float(v["zoom"])]]
    return d


def chart(rows: list[dict], path, title: str = "نسخ الإعلان — مقارنة") -> Path:
    """A comparison chart as a PNG, drawn with PIL so it needs nothing else installed."""
    from PIL import Image, ImageDraw, ImageFont
    W, row_h, head_h = 900, 40, 70
    H = head_h + row_h * (len(rows) + 1) + 20
    im = Image.new("RGB", (W, H), (14, 58, 67))
    dr = ImageDraw.Draw(im)

    def font(sz):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                continue
        return ImageFont.load_default()

    dr.text((W - 20, 22), title, fill=(247, 242, 231), font=font(24), anchor="ra")
    cols = [("الاسم", 320), ("المدة", 120), ("التكبير", 150), ("اللون", 140)]
    x = W - 20
    xs = []
    for label, w in cols:
        dr.text((x, head_h - 18), label, fill=(143, 214, 196), font=font(16), anchor="ra")
        xs.append(x)
        x -= w
    dr.line([(20, head_h + 6), (W - 20, head_h + 6)], fill=(18, 65, 75), width=2)
    for r, row in enumerate(rows, start=1):
        y = head_h + 6 + row_h * r
        if r % 2 == 0:
            dr.rectangle([20, y, W - 20, y + row_h], fill=(12, 50, 58))
        vals = [row.get("short") or row["name"], f"{row['secs']:g} ث", f"{int(round((row['zoom'] - 1) * 100))}%", WARM.get(row["warm"], str(row["warm"]))]
        for (label, w), x, val in zip(cols, xs, vals):
            colour = (255, 138, 112) if label == "الاسم" and row.get("rendered") else (247, 242, 231)
            dr.text((x, y + 10), str(val), fill=colour, font=font(16), anchor="ra")
        dr.line([(20, y + row_h), (W - 20, y + row_h)], fill=(18, 65, 75))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    return p


def save_all(doc: dict, rows: list[dict], work) -> list[dict]:
    """Write every variant as a project file so each one can be opened, checked and rendered on its own."""
    out_dir = Path(work) / "variants"
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for row in rows:
        d = build(doc, row)
        f = out_dir / f"variant-{row['i']:02d}.json"
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        saved.append({**row, "short": f"نسخة {row['i']:02d}", "file": str(f), "duration": round(T.duration(d), 2)})
    return saved
