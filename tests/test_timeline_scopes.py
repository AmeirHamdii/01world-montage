"""M5 (scopes): the numbers the panel shows are the ones ffmpeg measures on the same file."""
import re
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _clip(tmp_path, col):
    from o1montage.common import ffmpeg
    from pathlib import Path
    p = Path(tmp_path) / f"{col.replace('0x', '')}.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"color=c={col}:s=160x240:r=24", "-t", "1", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(p)], check=True)
    doc = T.new(160, 240, 24)
    m = T.add_media(doc, str(p), "video", 1.0)
    return doc, T.add_clip(doc, "V1", m, 0.0, 0.0, 1.0), p


def test_black_mid_and_white_land_where_they_should(tmp_path):
    for col, want, peak in (("black", 16.0, 0), ("0x808080", 126.0, 8), ("white", 235.0, 15)):
        doc, cid, _ = _clip(tmp_path, col)
        s = R.scopes(doc, cid)
        assert abs(s["yavg"] - want) <= 1.5, (col, s)
        assert s["ymin"] == s["ymax"] == s["yavg"]
        assert s["histogram"].index(max(s["histogram"])) == peak, (col, s["histogram"])


def test_the_numbers_match_an_independent_ffmpeg_measurement(tmp_path):
    from o1montage.common import ffmpeg
    doc, cid, path = _clip(tmp_path, "0x3366AA")
    mine = R.scopes(doc, cid)
    out = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(path), "-vf",
                          "signalstats,metadata=print:file=-", "-f", "null", "-"],
                         capture_output=True, text=True)
    txt = out.stderr + out.stdout
    theirs = {k: float(re.findall(rf"signalstats\.{k}=([0-9.]+)", txt)[-1])
              for k in ("YMIN", "YAVG", "YMAX", "SATAVG")}
    assert abs(mine["yavg"] - theirs["YAVG"]) < 0.51
    assert abs(mine["ymin"] - theirs["YMIN"]) < 0.51
    assert abs(mine["ymax"] - theirs["YMAX"]) < 0.51
    assert abs(mine["satavg"] - theirs["SATAVG"]) < 0.51


def test_an_audio_clip_has_no_picture_to_measure(tmp_path):
    doc, cid, path = _clip(tmp_path, "white")
    m = T.add_media(doc, str(path), "audio", 1.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 1.0)
    with pytest.raises(T.TimelineError):
        R.scopes(doc, a)
