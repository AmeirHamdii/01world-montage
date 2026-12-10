"""M4 (chroma key): cutting a flat colour out of a clip so the track below shows through."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _stack(tmp_path):
    from o1montage.common import ffmpeg
    from pathlib import Path
    doc = T.new(160, 240, 24)
    made = {}
    for name, col in (("bg", "0x0000FF"), ("fg", "0x00FF00")):
        p = Path(tmp_path) / f"{name}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={col}:s=160x240:r=24", "-t", "2", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        made[name] = T.add_media(doc, str(p), "video", 2.0)
    T.add_clip(doc, "V1", made["bg"], 0.0, 0.0, 2.0)
    v2 = T.add_track(doc, "video")
    fg = T.add_clip(doc, v2, made["fg"], 0.0, 0.0, 2.0)
    return doc, fg


def _pixel(out, tmp_path, t="1"):
    from o1montage.common import ffmpeg
    from PIL import Image
    p = tmp_path / f"px{t}.png"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                    "-frames:v", "1", str(p)], check=True)
    return Image.open(p).convert("RGB").getpixel((80, 120))


def test_the_key_is_validated_and_cleared(tmp_path):
    doc, fg = _stack(tmp_path)
    assert "chroma" not in [c for c in doc["clips"] if c["id"] == fg][0]
    T.set_chroma(doc, fg, True, "green", 0.12, 0.05)
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_chroma(doc, fg, True, "magenta", 0.12, 0.05)
    with pytest.raises(T.TimelineError):
        T.set_chroma(doc, fg, True, "green", 0.9, 0.05)
    with pytest.raises(T.TimelineError):
        T.set_chroma(doc, fg, True, "green", 0.12, 0.9)
    T.set_chroma(doc, fg, False)
    assert "chroma" not in [c for c in doc["clips"] if c["id"] == fg][0]


def test_an_audio_clip_cannot_be_keyed(tmp_path):
    doc, fg = _stack(tmp_path)
    m = T.add_media(doc, str(tmp_path / "bg.mp4"), "audio", 2.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 2.0)
    with pytest.raises(T.TimelineError):
        T.set_chroma(doc, a, True, "green")


def test_the_render_shows_the_track_below_through_the_key(tmp_path):
    doc, fg = _stack(tmp_path)
    green = _pixel(R.render(doc, tmp_path / "plain.mp4"), tmp_path)
    assert green[1] > 200 and green[2] < 60
    T.set_chroma(doc, fg, True, "green", 0.12, 0.05)
    keyed = _pixel(R.render(doc, tmp_path / "keyed.mp4"), tmp_path)
    assert keyed[2] > 200 and keyed[1] < 60
