import pytest

from o1montage import timeline as T
from o1montage import brand_kit as B


def project(tmp_path):
    src = tmp_path / "a.mp4"
    src.write_bytes(b"x")
    d = T.new(1080, 1920, 30)
    m = T.add_media(d, str(src), "video", 4.0)
    a = T.add_clip(d, "V1", m, 0.0, 0.0, 2.0)
    b = T.add_clip(d, "V1", m, 2.0, 2.0, 4.0)
    return d, a, b


def test_the_brand_kit_is_there_with_the_four_colours(tmp_path):
    k = B.kit("01 World", tmp_path)
    assert k["colors"] == B.BRAND_COLORS and k["handle"] == "@01worldagency"


def test_grab_and_apply_move_the_look_and_not_the_timing(tmp_path):
    d, a, b = project(tmp_path)
    T.set_grade(d, a, contrast=1.2, warmth=0.15)
    T.set_transfer(d, a, "slog3")
    look = B.grab(d, a)
    assert set(look) == {"grade", "transfer"}
    start_b = T.clip_of(d, b)["start"]
    B.apply(d, b, look)
    cb = T.clip_of(d, b)
    assert cb["grade"] == look["grade"] and cb["transfer"] == "slog3"
    assert cb["start"] == start_b, "القالب مبيحرّكش الكليب"


def test_applying_an_empty_look_clears_the_colour_work(tmp_path):
    d, a, b = project(tmp_path)
    T.set_grade(d, b, contrast=1.3)
    B.apply(d, b, {})
    assert "grade" not in T.clip_of(d, b)


def test_saving_and_loading_a_look_survives_a_restart(tmp_path):
    d, a, b = project(tmp_path)
    T.set_wheels(d, a, lift_r=0.02)
    B.save_look("دافئ", tmp_path, B.grab(d, a))
    again = B.look("دافئ", tmp_path)
    assert again["wheels"]["lift"]["r"] == pytest.approx(0.02)
    assert "دافئ" in B.kits(tmp_path)["01 World"]["looks"]
    assert B.delete_look("دافئ", tmp_path) is True
    with pytest.raises(B.BrandError):
        B.look("دافئ", tmp_path)


def test_unknown_kit_and_look_raise(tmp_path):
    with pytest.raises(B.BrandError):
        B.kit("nope", tmp_path)
    with pytest.raises(B.BrandError):
        B.look("nope", tmp_path)


def test_a_saved_look_is_a_copy_not_a_reference(tmp_path):
    d, a, b = project(tmp_path)
    T.set_grade(d, a, contrast=1.2)
    B.save_look("نسخة", tmp_path, B.grab(d, a))
    T.set_grade(d, a, contrast=1.9)
    assert B.look("نسخة", tmp_path)["grade"]["contrast"] == pytest.approx(1.2)
