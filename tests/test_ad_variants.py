import pytest

from o1montage import timeline as T
from o1montage import ad_variants as A


def project(tmp_path, seconds=20.0):
    src = tmp_path / "a.mp4"
    src.write_bytes(b"x")
    d = T.new(1080, 1920, 30)
    m = T.add_media(d, str(src), "video", seconds)
    T.add_clip(d, "V1", m, 0.0, 0.0, seconds)
    return d


def test_ten_variants_with_distinct_names_and_settings(tmp_path):
    d = project(tmp_path)
    rows = A.plan(d, 10)
    assert len(rows) == 10
    assert len({r["name"] for r in rows}) == 10
    assert {r["zoom"] for r in rows} == {1.0, 1.1, 1.18}
    assert {r["warm"] for r in rows} == {0.0, 0.15, -0.1}


def test_a_variant_is_shorter_and_warmer_and_leaves_the_original_alone(tmp_path):
    d = project(tmp_path)
    before = T.duration(d)
    v = [r for r in A.plan(d) if r["secs"] == 5.0 and r["warm"] == 0.15][0]
    made = A.build(d, v)
    assert T.duration(made) == pytest.approx(5.0, abs=0.1)
    assert T.duration(d) == pytest.approx(before)
    clip = made["clips"][0]
    assert clip["grade"]["warmth"] == pytest.approx(0.15)


def test_zoom_writes_keyframes_and_a_plain_variant_does_not(tmp_path):
    d = project(tmp_path)
    rows = A.plan(d)
    zoom = A.build(d, [r for r in rows if r["zoom"] == 1.18][0])
    assert zoom["clips"][0]["kf"]["scale"][-1][1] == pytest.approx(1.18)
    plain = A.build(d, [r for r in rows if r["zoom"] == 1.0 and r["warm"] == 0.0][0])
    assert not plain["clips"][0].get("kf")


def test_short_timeline_never_asks_for_more_than_it_has(tmp_path):
    d = project(tmp_path, seconds=6.0)
    rows = A.plan(d, 10)
    assert all(r["secs"] <= 6.0 for r in rows)
    made = A.build(d, [r for r in rows if r["secs"] == 6.0][0])
    assert T.duration(made) <= 6.05


def test_chart_and_saved_files(tmp_path):
    from PIL import Image
    d = project(tmp_path)
    rows = A.save_all(d, A.plan(d, 10), tmp_path)
    assert len(rows) == 10 and all(pytest and __import__("pathlib").Path(r["file"]).is_file() for r in rows)
    p = A.chart(rows, tmp_path / "chart.png")
    im = Image.open(p)
    assert im.size[0] == 900 and im.size[1] > 300
