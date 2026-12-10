"""M5 (colour, first slice): a plain grade per clip, and a render that really changes the picture."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _clip(tmp_path, col="0x808080"):
    from o1montage.common import ffmpeg
    from pathlib import Path
    p = Path(tmp_path) / "g.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"color=c={col}:s=160x240:r=24", "-t", "1", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(p)], check=True)
    doc = T.new(160, 240, 24)
    m = T.add_media(doc, str(p), "video", 1.0)
    return doc, T.add_clip(doc, "V1", m, 0.0, 0.0, 1.0)


def _px(out, tmp_path):
    from o1montage.common import ffmpeg
    from PIL import Image
    p = tmp_path / "px.png"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", "0.5", "-i", str(out),
                    "-frames:v", "1", str(p)], check=True)
    return Image.open(p).convert("RGB").getpixel((80, 120))


def test_the_grade_is_validated_and_defaults_clear_it(tmp_path):
    doc, cid = _clip(tmp_path)
    T.set_grade(doc, cid, brightness=0.2)
    assert T.check(doc) == []
    assert abs(T.clip_of(doc, cid)["grade"]["brightness"] - 0.2) < 1e-6
    with pytest.raises(T.TimelineError):
        T.set_grade(doc, cid, brightness=2.0)
    with pytest.raises(T.TimelineError):
        T.set_grade(doc, cid, gamma=1.2)
    T.set_grade(doc, cid, brightness=0.0)
    assert "grade" not in T.clip_of(doc, cid)      # back to the defaults means no grade at all


def test_an_audio_clip_cannot_be_graded(tmp_path):
    doc, cid = _clip(tmp_path)
    m = T.add_media(doc, str(tmp_path / "g.mp4"), "audio", 1.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 1.0)
    with pytest.raises(T.TimelineError):
        T.set_grade(doc, a, brightness=0.2)


def test_the_render_really_brightens(tmp_path):
    doc, cid = _clip(tmp_path)
    flat = _px(R.render(doc, tmp_path / "flat.mp4"), tmp_path)
    assert abs(flat[0] - 128) <= 6
    T.set_grade(doc, cid, brightness=0.25)
    bright = _px(R.render(doc, tmp_path / "bright.mp4"), tmp_path)
    assert bright[0] > flat[0] + 40


def test_saturation_removes_colour(tmp_path):
    doc, cid = _clip(tmp_path, "0xFF0000")
    red = _px(R.render(doc, tmp_path / "red.mp4"), tmp_path)
    assert red[0] > 200 and red[1] < 60
    T.set_grade(doc, cid, saturation=0.0)
    grey = _px(R.render(doc, tmp_path / "grey.mp4"), tmp_path)
    assert abs(grey[0] - grey[1]) < 12 and abs(grey[1] - grey[2]) < 12
