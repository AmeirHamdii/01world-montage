"""M3 (audio): clip level, fades, and a measured loudness read-out from a real render."""
import pytest

from o1montage import timeline as T
from o1montage import timeline_render as R


def _tone_doc(tmp_path, gain=0.0, fade_out=0.0, track_gain=0.0):
    media = tmp_path / "tone.wav"
    if not media.is_file():
        import subprocess
        from o1montage.common import ffmpeg
        subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                        "-i", "sine=frequency=440:sample_rate=48000:duration=2", str(media)], check=True)
    doc = T.new(320, 240, 24)
    mid = T.add_media(doc, str(media), "audio", 2.0)
    cid = T.add_clip(doc, "A1", mid, 0.0, 0.0, 2.0)
    if gain or fade_out:
        T.set_clip_audio(doc, cid, gain=gain or None, fade_out=fade_out or None)
    if track_gain:
        T.set_track(doc, "A1", gain=track_gain)
    return doc, cid


def test_level_and_fades_are_validated(tmp_path):
    doc, cid = _tone_doc(tmp_path)
    T.set_clip_audio(doc, cid, gain=-6, fade_in=0.5, fade_out=0.5)
    c = T.clip_of(doc, cid)
    assert (c["gain"], c["fade_in"], c["fade_out"]) == (-6.0, 0.5, 0.5)
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_clip_audio(doc, cid, fade_in=1.5, fade_out=1.0)   # longer than the clip
    with pytest.raises(T.TimelineError):
        T.set_clip_audio(doc, cid, gain=-200)
    with pytest.raises(T.TimelineError):
        T.set_track(doc, "A1", gain=99)


def test_check_catches_fades_that_do_not_fit(tmp_path):
    doc, cid = _tone_doc(tmp_path)
    T.clip_of(doc, cid)["fade_in"] = 1.4
    T.clip_of(doc, cid)["fade_out"] = 1.0
    assert any("fades are longer" in b for b in T.check(doc))


def test_a_lower_level_really_renders_quieter(tmp_path):
    loud, _ = _tone_doc(tmp_path)
    quiet, _ = _tone_doc(tmp_path, gain=-12)
    a = R.render_measured(loud, tmp_path / "loud.mp4")
    b = R.render_measured(quiet, tmp_path / "quiet.mp4")
    assert a["lufs"] > -30 and b["lufs"] > float("-inf")
    assert 9.0 < a["lufs"] - b["lufs"] < 15.0


def test_a_fade_out_lowers_the_measured_loudness(tmp_path):
    flat, _ = _tone_doc(tmp_path)
    faded, _ = _tone_doc(tmp_path, fade_out=1.2)
    a = R.render_measured(flat, tmp_path / "flat.mp4")
    b = R.render_measured(faded, tmp_path / "faded.mp4")
    assert a["lufs"] - b["lufs"] > 1.0


def test_a_track_level_moves_the_mix(tmp_path):
    flat, _ = _tone_doc(tmp_path)
    lower, _ = _tone_doc(tmp_path, track_gain=-10)
    a = R.render_measured(flat, tmp_path / "tflat.mp4")
    b = R.render_measured(lower, tmp_path / "tlower.mp4")
    assert a["lufs"] - b["lufs"] > 7.0
