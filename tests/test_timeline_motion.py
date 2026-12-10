"""M4 (motion): keyframes on a clip, the straight-line expression they become, and a render that really moves."""
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _clip(tmp_path):
    src = tmp_path / "src.mp4"
    if not src.is_file():
        from o1montage.common import ffmpeg
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", "testsrc=size=320x480:rate=24", "-t", "2", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(src)], check=True)
    doc = T.new(320, 480, 24)
    mid = T.add_media(doc, str(src), "video", 2.0)
    cid = T.add_clip(doc, "V1", mid, 0.0, 0.0, 2.0)
    return doc, cid


def test_keyframes_are_kept_in_order_and_validated(tmp_path):
    doc, cid = _clip(tmp_path)
    T.set_keyframe(doc, cid, "scale", 1.0, 1.5)
    T.set_keyframe(doc, cid, "scale", 0.0, 1.0)
    T.set_keyframe(doc, cid, "scale", 1.0, 1.6)
    assert T.clip_of(doc, cid)["kf"]["scale"] == [[0.0, 1.0], [1.0, 1.6]]
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_keyframe(doc, cid, "scale", 5.0, 1.2)
    with pytest.raises(T.TimelineError):
        T.set_keyframe(doc, cid, "opacity", 0.5, 1.0)
    with pytest.raises(T.TimelineError):
        T.set_keyframe(doc, cid, "scale", 0.5, 0.0)
    T.del_keyframe(doc, cid, "scale", 1.0)
    assert T.clip_of(doc, cid)["kf"]["scale"] == [[0.0, 1.0]]
    T.del_keyframe(doc, cid, "scale")
    assert T.clip_of(doc, cid)["kf"] == {}


def test_the_expression_holds_the_ends_and_joins_the_points():
    e = R._kf_expr([[0.0, 1.0], [2.0, 3.0]], 1.0)
    assert e.startswith("if(lt(on/FPS,0.000000),1.000000")
    assert "1.000000+(2.000000)*((on/FPS-0.000000)/2.000000)" in e
    assert R._kf_expr([], 1.0) == "1.000000"
    assert R._kf_expr([[1.0, 2.0]], 1.0) == "2.000000"


def test_a_keyframed_clip_renders_frames_that_differ(tmp_path):
    doc, cid = _clip(tmp_path)
    T.set_keyframe(doc, cid, "scale", 0.0, 1.0)
    T.set_keyframe(doc, cid, "scale", 1.9, 2.0)
    out = R.render(doc, tmp_path / "kf.mp4")
    frames = []
    for t in ("0.2", "1.8"):
        p = tmp_path / f"f{t}.png"
        from o1montage.common import ffmpeg
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-ss", t, "-i", str(out),
                        "-frames:v", "1", str(p)], check=True)
        frames.append(p.read_bytes())
    assert frames[0] != frames[1]
    assert len(frames[0]) > len(frames[1])


def test_a_plain_clip_does_not_use_the_animated_path(tmp_path):
    doc, cid = _clip(tmp_path)
    cmd = " ".join(R.build(doc, tmp_path / "plain.mp4"))
    assert "zoompan" not in cmd
    T.set_keyframe(doc, cid, "x", 0.0, 0.0)
    T.set_keyframe(doc, cid, "x", 1.5, 40.0)
    cmd2 = " ".join(R.build(doc, tmp_path / "moved.mp4"))
    assert "zoompan" in cmd2 and "x='" in cmd2
