"""M5 (colour wheels): lift, gain and gamma per channel, and a render that moves each channel on its own."""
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


def test_the_wheels_are_validated_and_defaults_clear_them(tmp_path):
    doc, cid = _clip(tmp_path)
    T.set_wheels(doc, cid, lift_r=0.1)
    assert T.check(doc) == []
    assert abs(T.clip_of(doc, cid)["wheels"]["lift"]["r"] - 0.1) < 1e-6
    with pytest.raises(T.TimelineError):
        T.set_wheels(doc, cid, lift_r=0.9)
    with pytest.raises(T.TimelineError):
        T.set_wheels(doc, cid, gamma_x=1.2)
    T.set_wheels(doc, cid, lift_r=0.0)
    assert "wheels" not in T.clip_of(doc, cid)


def test_each_channel_moves_on_its_own(tmp_path):
    doc, cid = _clip(tmp_path)
    flat = _px(R.render(doc, tmp_path / "flat.mp4"), tmp_path)
    T.set_wheels(doc, cid, lift_r=0.12)
    red = _px(R.render(doc, tmp_path / "red.mp4"), tmp_path)
    assert red[0] > flat[0] + 10 and abs(red[1] - flat[1]) < 6
    T.set_wheels(doc, cid, lift_r=0.0, gamma_b=1.6)
    blue = _px(R.render(doc, tmp_path / "blue.mp4"), tmp_path)
    assert blue[2] > flat[2] + 15 and abs(blue[0] - flat[0]) < 8
    T.set_wheels(doc, cid, gamma_b=1.0, gain_g=0.85)
    green = _px(R.render(doc, tmp_path / "green.mp4"), tmp_path)
    assert green[1] < flat[1] - 10


def test_an_audio_clip_has_no_wheels(tmp_path):
    doc, cid = _clip(tmp_path)
    m = T.add_media(doc, str(tmp_path / "g.mp4"), "audio", 1.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 1.0)
    with pytest.raises(T.TimelineError):
        T.set_wheels(doc, a, lift_r=0.1)
