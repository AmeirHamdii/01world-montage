"""M5 (log): S-Log3 to Rec.709, checked against the documented transfer function rather than against itself."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _clips(tmp_path, values=(0, 104, 255)):
    from o1montage.common import ffmpeg
    from pathlib import Path
    doc = T.new(160, 240, 24)
    made = []
    for n, v in enumerate(values):
        p = Path(tmp_path) / f"c{v}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c=0x{v:02X}{v:02X}{v:02X}:s=160x240:r=24", "-t", "1", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        m = T.add_media(doc, str(p), "video", 1.0)
        made.append(T.add_clip(doc, "V1", m, float(n), 0.0, 1.0))
    return doc, made


def _px(out, tmp_path, t):
    from o1montage.common import ffmpeg
    from PIL import Image
    p = tmp_path / f"px{t}.png"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                    "-frames:v", "1", str(p)], check=True)
    return Image.open(p).convert("RGB").getpixel((80, 120))


def test_the_transfer_is_validated_and_cleared(tmp_path):
    doc, cids = _clips(tmp_path)
    T.set_transfer(doc, cids[0], "slog3")
    assert T.check(doc) == []
    assert T.clip_of(doc, cids[0])["transfer"] == "slog3"
    with pytest.raises(T.TimelineError):
        T.set_transfer(doc, cids[0], "vlog")
    T.set_transfer(doc, cids[0], None)
    assert "transfer" not in T.clip_of(doc, cids[0])


def test_the_curve_matches_the_documented_slog3_formula(tmp_path):
    doc, cids = _clips(tmp_path)
    for cid in cids:
        T.set_transfer(doc, cid, "slog3")
    out = R.render(doc, tmp_path / "log.mp4")
    black = _px(out, tmp_path, "0.5")[0]
    grey = _px(out, tmp_path, "1.5")[0]
    white = _px(out, tmp_path, "2.5")[0]
    assert black <= 6 and white >= 250                       # the ends stay at the ends
    # S-Log3 code 0.408 (104/255) is 18% grey; Rec.709 puts that at about 0.40 of the code range
    lin = 0.19 * 10 ** ((104 / 255 * 1023 - 420) / 261.5) - 0.01
    want = (1.099 * lin ** 0.45 - 0.099) * 255
    assert abs(grey - want) < 8, (grey, want)


def test_without_the_transfer_the_clip_is_untouched(tmp_path):
    doc, cids = _clips(tmp_path)
    out = R.render(doc, tmp_path / "plain.mp4")
    assert abs(_px(out, tmp_path, "1.5")[0] - 104) <= 6
