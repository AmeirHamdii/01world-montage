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


# ---- tone control (EQ) and the noise reducer ----

def _tone(tmp_path, freq=100, noise=False):
    name = f"tone{freq}{'-noise' if noise else ''}.wav"
    media = tmp_path / name
    if not media.is_file():
        import subprocess
        from o1montage.common import ffmpeg
        src = f"sine=frequency={freq}:sample_rate=48000:duration=2"
        if noise:
            src += f"[s];anoisesrc=d=2:c=pink:a=0.05[n];[s][n]amix=inputs=2:normalize=0"
            subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                            "-i", src, str(media)], check=True)
        else:
            subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                            "-i", src, str(media)], check=True)
    doc = T.new(320, 240, 24)
    mid = T.add_media(doc, str(media), "audio", 2.0)
    cid = T.add_clip(doc, "A1", mid, 0.0, 0.0, 2.0)
    return doc, cid


def test_eq_is_set_and_validated(tmp_path):
    doc, cid = _tone(tmp_path)
    T.set_clip_fx(doc, cid, eq={"low": 6, "mid": -3})
    c = T.clip_of(doc, cid)
    assert c["eq"] == {"low": 6.0, "mid": -3.0, "high": 0.0}
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_clip_fx(doc, cid, eq={"sub": 4})
    with pytest.raises(T.TimelineError):
        T.set_clip_fx(doc, cid, eq={"high": 40})


def test_a_low_shelf_boost_lifts_a_low_tone_and_barely_touches_a_mid_tone(tmp_path):
    low_doc, low_cid = _tone(tmp_path, 100)
    flat_low = R.render_measured(low_doc, tmp_path / "f100.mp4")
    T.set_clip_fx(low_doc, low_cid, eq={"low": 12})
    boosted_low = R.render_measured(low_doc, tmp_path / "b100.mp4")
    mid_doc, mid_cid = _tone(tmp_path, 440)
    flat_mid = R.render_measured(mid_doc, tmp_path / "f440.mp4")
    T.set_clip_fx(mid_doc, mid_cid, eq={"low": 12})
    boosted_mid = R.render_measured(mid_doc, tmp_path / "b440.mp4")
    assert boosted_low["lufs"] - flat_low["lufs"] > 6.0
    assert boosted_mid["lufs"] - flat_mid["lufs"] < 3.0


def test_the_noise_reducer_renders_and_keeps_the_level_close(tmp_path):
    doc, cid = _tone(tmp_path, 440, noise=True)
    plain = R.render_measured(doc, tmp_path / "plain.mp4")
    T.set_clip_fx(doc, cid, denoise=True)
    assert T.clip_of(doc, cid)["denoise"] is True
    cleaned = R.render_measured(doc, tmp_path / "clean.mp4")
    assert cleaned["lufs"] > float("-inf")
    assert abs(cleaned["lufs"] - plain["lufs"]) < 6.0


def test_before_and_after_are_two_listens_of_the_same_range(tmp_path):
    doc, cid = _tone(tmp_path, 440)
    T.set_clip_audio(doc, cid, gain=-12, fade_in=0.2)
    out = R.clip_ab(doc, cid, tmp_path / "ab", seconds=1.5)
    from pathlib import Path
    before, after = Path(out["before"]), Path(out["after"])
    assert before.is_file() and after.is_file()
    assert R.lufs(before) - R.lufs(after) > 6.0        # the processed take is the quieter one


# ---- ducking (music under the voice) and the delivery gate ----

def _voice_and_music(tmp_path, duck=0.0):
    import subprocess
    from o1montage.common import ffmpeg
    files = {}
    for name, freq in (("voice", 300), ("music", 600)):
        p = tmp_path / f"{name}.wav"
        if not p.is_file():
            subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                            "-i", f"sine=frequency={freq}:sample_rate=48000:duration=2", str(p)], check=True)
        files[name] = p
    doc = T.new(320, 240, 24)
    mv = T.add_media(doc, str(files["voice"]), "audio", 2.0)
    mm = T.add_media(doc, str(files["music"]), "audio", 2.0)
    T.add_clip(doc, "A1", mv, 0.0, 0.0, 2.0)
    T.set_track(doc, "A1", role="voice")
    a2 = T.add_track(doc, "audio")
    T.add_clip(doc, a2, mm, 0.0, 0.0, 2.0)
    T.set_track(doc, a2, role="music", duck=duck)
    return doc


def test_roles_and_ducking_are_validated(tmp_path):
    doc = _voice_and_music(tmp_path)
    assert T.check(doc) == []
    with pytest.raises(T.TimelineError):
        T.set_track(doc, "A1", role="narration")
    with pytest.raises(T.TimelineError):
        T.set_track(doc, "A1", duck=6)


def test_ducking_puts_a_compressor_keyed_by_the_voice_in_the_graph(tmp_path):
    cmd = " ".join(R.build(_voice_and_music(tmp_path, duck=-12), tmp_path / "g.mp4"))
    assert "sidechaincompress" in cmd and "asplit" in cmd
    plain = " ".join(R.build(_voice_and_music(tmp_path, duck=0.0), tmp_path / "p.mp4"))
    assert "sidechaincompress" not in plain


def test_ducking_makes_the_mix_quieter_under_the_voice(tmp_path):
    plain = R.render_measured(_voice_and_music(tmp_path, duck=0.0), tmp_path / "mix_plain.mp4")
    ducked = R.render_measured(_voice_and_music(tmp_path, duck=-12.0), tmp_path / "mix_ducked.mp4")
    assert plain["lufs"] - ducked["lufs"] > 0.8


def test_delivery_lands_inside_the_window(tmp_path):
    quiet, cid = _tone(tmp_path, 440)
    T.set_clip_audio(quiet, cid, gain=-20)
    fixed = R.deliver(quiet, tmp_path / "quiet.mp4")
    assert fixed["fixed"] is True and fixed["before"] < -20
    assert -15.0 <= fixed["lufs"] <= -13.0 and fixed["ok"] is True

    good, cid2 = _tone(tmp_path, 440)
    T.set_clip_audio(good, cid2, gain=8)
    kept = R.deliver(good, tmp_path / "good.mp4")
    assert kept["fixed"] is False and kept["ok"] is True
    assert -15.0 <= kept["lufs"] <= -13.0
