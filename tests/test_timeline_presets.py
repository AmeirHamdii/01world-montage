"""M4 (motion presets): a preset writes two ordinary keyframes the user can edit or delete afterwards."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _clip(tmp_path, ln=2.0):
    from o1montage.common import ffmpeg
    from pathlib import Path
    p = Path(tmp_path) / "src.mp4"
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=160x240:rate=24", "-t", "3", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(p)], check=True)
    doc = T.new(160, 240, 24)
    m = T.add_media(doc, str(p), "video", 3.0)
    return doc, T.add_clip(doc, "V1", m, 0.0, 0.0, ln)


def test_a_preset_writes_the_head_and_the_tail(tmp_path):
    doc, cid = _clip(tmp_path)
    T.apply_motion_preset(doc, cid, "push_in")
    kf = T.clip_of(doc, cid)["kf"]["scale"]
    assert len(kf) == 2 and kf[0][0] == 0.0 and kf[0][1] == 1.0 and kf[1][1] == 1.12
    assert abs(kf[1][0] - 1.95) < 1e-6
    assert T.check(doc) == []
    T.del_keyframe(doc, cid, "scale")                 # the preset is just keyframes, so it can be removed
    assert T.clip_of(doc, cid)["kf"] == {}


def test_an_unknown_preset_and_an_audio_clip_are_refused(tmp_path):
    doc, cid = _clip(tmp_path)
    with pytest.raises(T.TimelineError):
        T.apply_motion_preset(doc, cid, "wobble")
    m = T.add_media(doc, str(tmp_path / "src.mp4"), "audio", 3.0)
    a = T.add_clip(doc, "A1", m, 0.0, 0.0, 2.0)
    with pytest.raises(T.TimelineError):
        T.apply_motion_preset(doc, a, "push_in")


def test_the_preset_really_moves_the_picture(tmp_path):
    from o1montage.common import ffmpeg
    doc, cid = _clip(tmp_path)
    T.apply_motion_preset(doc, cid, "push_in")
    out = R.render(doc, tmp_path / "preset.mp4")
    shots = []
    for t in ("0.2", "1.8"):
        p = tmp_path / f"p{t}.png"
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                        "-frames:v", "1", str(p)], check=True)
        shots.append(p.read_bytes())
    assert shots[0] != shots[1]
