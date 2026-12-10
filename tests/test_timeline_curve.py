"""M5 (curves): three handles on the luma curve, and a render that really lifts the midtones."""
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


def test_the_curve_is_validated_and_defaults_clear_it(tmp_path):
    doc, cid = _clip(tmp_path)
    T.set_curve(doc, cid, mid=0.62)
    assert T.check(doc) == []
    assert abs(T.clip_of(doc, cid)["curve"]["mid"] - 0.62) < 1e-6
    with pytest.raises(T.TimelineError):
        T.set_curve(doc, cid, mid=1.4)
    with pytest.raises(T.TimelineError):
        T.set_curve(doc, cid, shoulder=0.4)
    T.set_curve(doc, cid, mid=0.5)
    assert "curve" not in T.clip_of(doc, cid)


def test_the_render_lifts_the_midtones(tmp_path):
    doc, cid = _clip(tmp_path)
    flat = _px(R.render(doc, tmp_path / "flat.mp4"), tmp_path)
    assert abs(flat[0] - 128) <= 6
    T.set_curve(doc, cid, mid=0.7)
    lifted = _px(R.render(doc, tmp_path / "lifted.mp4"), tmp_path)
    assert lifted[0] > flat[0] + 30
    T.set_curve(doc, cid, mid=0.3)
    dropped = _px(R.render(doc, tmp_path / "dropped.mp4"), tmp_path)
    assert dropped[0] < flat[0] - 30


def test_an_audio_clip_cannot_carry_a_curve(tmp_path):
    doc, cid = _clip(tmp_path)
    m = T.add_media(doc, str(tmp_path / "g.mp4"), "audio", 1.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 1.0)
    with pytest.raises(T.TimelineError):
        T.set_curve(doc, a, mid=0.7)
