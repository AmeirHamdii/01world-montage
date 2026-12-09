"""M1 artwork: the filmstrip and waveform the timeline page draws on clips."""
import io
import subprocess

import pytest
from PIL import Image

from o1montage import timeline_media as M
from o1montage.common import ffmpeg


def clip_file(p, seconds=2.0, audio=True):
    cmd = [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
           "-i", f"testsrc=size=320x240:rate=24"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000"]
    cmd += ["-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-c:a", "aac", "-shortest"]
    subprocess.run(cmd + [str(p)], check=True)
    return p


def test_strip_is_a_row_of_frames_and_is_cached(tmp_path):
    src = clip_file(tmp_path / "a.mp4")
    data = M.strip(src, 0.2, 1.4, n=5, h=48, work=tmp_path)
    im = Image.open(io.BytesIO(data))
    assert im.format == "PNG" and im.height == 48
    assert im.width > 48 * 2                      # several frames side by side
    assert len({im.getpixel((x, 24)) for x in range(0, im.width, 20)}) > 1   # not one flat colour
    before = sorted((tmp_path / "thumbs").glob("*.png"))
    again = M.strip(src, 0.2, 1.4, n=5, h=48, work=tmp_path)
    assert again == data and sorted((tmp_path / "thumbs").glob("*.png")) == before   # served from the cache


def test_wave_has_ink_for_sound_and_none_for_silence(tmp_path):
    loud = M.wave(clip_file(tmp_path / "s.mp4"), 0, 1.5, w=200, h=40, work=tmp_path)
    im = Image.open(io.BytesIO(loud)).convert("RGBA")
    assert im.size == (200, 40) and im.getchannel("A").getextrema()[1] > 0
    quiet = M.wave(clip_file(tmp_path / "q.mp4", audio=False), 0, 1.5, w=200, h=40, work=tmp_path)
    iq = Image.open(io.BytesIO(quiet)).convert("RGBA")
    assert iq.size == (200, 40) and iq.getchannel("A").getextrema()[1] == 0


def test_bad_requests_are_clamped_not_fatal(tmp_path):
    src = clip_file(tmp_path / "b.mp4", seconds=1.0)
    im = Image.open(io.BytesIO(M.strip(src, 1.0, 1.0, n=0, h=1, work=tmp_path)))   # empty range, silly sizes
    assert im.height >= 24 and im.width >= 1
    w = Image.open(io.BytesIO(M.wave(src, 5, 6, w=1, h=1, work=tmp_path)))          # past the end of the file
    assert w.size[0] >= 8 and w.size[1] >= 16
