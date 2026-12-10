"""M4 (transitions): a dissolve between two touching clips on one track, validated and rendered."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _two(tmp_path, gap=0.0):
    from o1montage.common import ffmpeg
    from pathlib import Path
    doc = T.new(160, 240, 24)
    ids = []
    for name, col in (("a", "red"), ("b", "blue")):
        p = Path(tmp_path) / f"{name}.mp4"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", f"color=c={col}:s=160x240:r=24", "-t", "3", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        ids.append(T.add_media(doc, str(p), "video", 3.0))
    a = T.add_clip(doc, "V1", ids[0], 0.0, 0.0, 2.0)
    b = T.add_clip(doc, "V1", ids[1], 2.0 + gap, 0.0, 2.0)
    return doc, a, b


def test_a_dissolve_needs_a_neighbour_and_a_short_length(tmp_path):
    doc, a, b = _two(tmp_path)
    assert T.xfade_pair(doc, a) is None
    T.set_transition(doc, a, "dissolve", 0.5)
    assert T.xfade_pair(doc, a)["id"] == b
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_transition(doc, a, "dissolve", 1.5)          # more than half the shorter clip
    with pytest.raises(T.TimelineError):
        T.set_transition(doc, a, "wipe", 0.4)              # not a known kind
    T.set_transition(doc, a, None)
    assert T.xfade_pair(doc, a) is None


def test_a_gap_means_no_transition(tmp_path):
    doc, a, b = _two(tmp_path, gap=0.5)
    with pytest.raises(T.TimelineError):
        T.set_transition(doc, a, "dissolve", 0.4)


def test_the_source_must_have_the_extra_frames(tmp_path):
    doc, a, b = _two(tmp_path)
    [c for c in doc["clips"] if c["id"] == a][0]["out"] = 2.8   # only 0.2s left in the file
    with pytest.raises(T.TimelineError):
        T.set_transition(doc, a, "dissolve", 0.5)


def test_the_render_mixes_the_two_clips_in_the_middle(tmp_path):
    from o1montage.common import ffmpeg
    from PIL import Image
    doc, a, b = _two(tmp_path)
    T.set_transition(doc, a, "dissolve", 0.5)
    out = R.render(doc, tmp_path / "out.mp4")

    def avg(t):
        p = tmp_path / f"f{t}.png"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                        "-frames:v", "1", str(p)], check=True)
        im = Image.open(p).convert("RGB")
        row = [im.getpixel((x, im.height // 2)) for x in range(0, im.width, 8)]
        return tuple(sum(c[i] for c in row) // len(row) for i in range(3))

    before, middle, after = avg("1.9"), avg("2.25"), avg("2.6")
    assert before[0] > 200 and before[2] < 60                  # red
    assert after[2] > 200 and after[0] < 60                    # blue
    assert 40 < middle[0] < 220 and 40 < middle[2] < 220       # half way between them
