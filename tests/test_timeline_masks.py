"""M4 (masks): a shape drawn by the app cuts the clip's picture, with a soft edge and an invert option."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _stack(tmp_path):
    from o1montage.common import ffmpeg
    from pathlib import Path
    doc = T.new(160, 240, 24)
    made = {}
    for name, col in (("bg", "0x0000FF"), ("fg", "0xFF0000")):
        p = Path(tmp_path) / f"{name}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={col}:s=160x240:r=24", "-t", "2", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        made[name] = T.add_media(doc, str(p), "video", 2.0)
    T.add_clip(doc, "V1", made["bg"], 0.0, 0.0, 2.0)
    v2 = T.add_track(doc, "video")
    fg = T.add_clip(doc, v2, made["fg"], 0.0, 0.0, 2.0)
    return doc, fg


def _pixels(out, tmp_path):
    from o1montage.common import ffmpeg
    from PIL import Image
    p = tmp_path / "px.png"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", "1", "-i", str(out),
                    "-frames:v", "1", str(p)], check=True)
    im = Image.open(p).convert("RGB")
    return im.getpixel((80, 120)), im.getpixel((5, 5))


def test_the_mask_is_validated_and_cleared(tmp_path):
    doc, fg = _stack(tmp_path)
    T.set_mask(doc, fg, "circle", 0.05)
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_mask(doc, fg, "star", 0.05)
    with pytest.raises(T.TimelineError):
        T.set_mask(doc, fg, "circle", 0.9)
    T.set_mask(doc, fg, None)
    assert "mask" not in [c for c in doc["clips"] if c["id"] == fg][0]


def test_an_audio_clip_cannot_carry_a_mask(tmp_path):
    doc, fg = _stack(tmp_path)
    m = T.add_media(doc, str(tmp_path / "bg.mp4"), "audio", 2.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 2.0)
    with pytest.raises(T.TimelineError):
        T.set_mask(doc, a, "circle")


def test_the_circle_keeps_the_middle_and_reveals_the_corner(tmp_path):
    doc, fg = _stack(tmp_path)
    middle, corner = _pixels(R.render(doc, tmp_path / "plain.mp4"), tmp_path)
    assert middle[0] > 200 and corner[0] > 200        # the clip covers the whole frame
    T.set_mask(doc, fg, "circle", 0.02)
    middle, corner = _pixels(R.render(doc, tmp_path / "masked.mp4"), tmp_path)
    assert middle[0] > 200                            # the middle of the shape is still the clip
    assert corner[2] > 200 and corner[0] < 60         # the corner is the track below


def test_invert_turns_the_shape_inside_out(tmp_path):
    doc, fg = _stack(tmp_path)
    T.set_mask(doc, fg, "circle", 0.02, invert=True)
    middle, corner = _pixels(R.render(doc, tmp_path / "inv.mp4"), tmp_path)
    assert middle[2] > 200 and middle[0] < 60
    assert corner[0] > 200
