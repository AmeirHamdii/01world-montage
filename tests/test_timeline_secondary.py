"""M5 (secondary): one colour band corrected on its own, and the other bands left alone."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _two(tmp_path):
    from o1montage.common import ffmpeg
    from pathlib import Path
    doc = T.new(160, 240, 24)
    ids = {}
    for name, col in (("blue", "0x3366AA"), ("red", "0xAA3333")):
        p = Path(tmp_path) / f"{name}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={col}:s=160x240:r=24", "-t", "1", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        ids[name] = T.add_media(doc, str(p), "video", 1.0)
    a = T.add_clip(doc, "V1", ids["blue"], 0.0, 0.0, 1.0)
    b = T.add_clip(doc, "V1", ids["red"], 1.0, 0.0, 1.0)
    return doc, a, b


def _px(out, tmp_path, t):
    from o1montage.common import ffmpeg
    from PIL import Image
    p = tmp_path / f"px{t}.png"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                    "-frames:v", "1", str(p)], check=True)
    return Image.open(p).convert("RGB").getpixel((80, 120))


def test_the_secondary_is_validated_and_cleared(tmp_path):
    doc, a, b = _two(tmp_path)
    T.set_secondary(doc, a, "blues", saturation=-1)
    assert T.check(doc) == []
    assert T.clip_of(doc, a)["secondary"]["band"] == "blues"
    with pytest.raises(T.TimelineError):
        T.set_secondary(doc, a, "purples", saturation=-1)
    with pytest.raises(T.TimelineError):
        T.set_secondary(doc, a, "blues", saturation=-2)
    T.set_secondary(doc, a, "blues", saturation=0.0)          # nothing left to do
    assert "secondary" not in T.clip_of(doc, a)
    T.set_secondary(doc, a, None)
    assert "secondary" not in T.clip_of(doc, a)


def test_only_the_chosen_band_changes(tmp_path):
    doc, a, b = _two(tmp_path)
    T.set_secondary(doc, a, "blues", saturation=-1)
    out = R.render(doc, tmp_path / "sec.mp4")
    blue = _px(out, tmp_path, "0.5")
    red = _px(out, tmp_path, "1.5")
    assert abs(blue[0] - blue[2]) < 20 and abs(blue[0] - blue[1]) < 20      # the blue clip went grey
    assert red[0] > 150 and red[1] < 80                                     # the red clip is untouched


def test_a_hue_shift_moves_the_band(tmp_path):
    doc, a, b = _two(tmp_path)
    T.set_secondary(doc, a, "blues", hue=40)
    shifted = _px(R.render(doc, tmp_path / "hue.mp4"), tmp_path, "0.5")
    assert shifted != (51, 102, 170)
    assert shifted[0] > 60                                                   # the blue moved towards another hue
