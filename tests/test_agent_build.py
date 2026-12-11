import pytest

from o1montage import timeline as T
from o1montage import agent_build as A


def files():
    return [{"path": f"/m/{n}.mp4", "kind": "video", "dur": d}
            for n, d in (("a", 20.0), ("b", 6.0), ("c", 30.0))]


def test_parse_reads_seconds_and_shape():
    p = A.parse("اعمل ريل ٣٠ ثانية من الفيديوهات")
    assert p["seconds"] == 30.0 and p["shape"] == "reel"
    p2 = A.parse("video for youtube 45 sec landscape")
    assert p2["seconds"] == 45.0 and p2["shape"] == "landscape"


def test_parse_defaults_and_hard_cuts():
    p = A.parse("اعمل مونتاج")
    assert p["seconds"] == 30.0 and p["dissolve"] == 0.3
    assert A.parse("ريل قطع مباشر")["dissolve"] == 0.0


def test_bad_length_is_refused():
    with pytest.raises(A.PlanError):
        A.parse("٥٠٠٠ ثانية")


def test_plan_orders_by_name_and_splits_the_length():
    p = A.plan(files(), "ريل ٢١ ثانية قطع مباشر")
    assert [c["path"].split("/")[-1] for c in p["cuts"]] == ["a.mp4", "b.mp4", "c.mp4"]
    assert all(c["out"] <= 7.05 for c in p["cuts"])
    assert p["duration"] <= 21.0


def test_build_gives_an_editable_timeline_with_dissolves():
    out = A.build(files(), "ريل ٢١ ثانية")
    doc = out["doc"]
    assert doc["settings"]["w"] == 1080 and doc["settings"]["h"] == 1920
    assert len(doc["clips"]) == 3
    assert sum(1 for c in doc["clips"] if c.get("xfade")) == 2
    assert T.duration(doc) > 15.0
    assert len(out["summary"]) == 3


def test_no_media_is_refused():
    with pytest.raises(A.PlanError):
        A.build([], "ريل ١٠ ثانية")


def test_a_request_can_name_its_files_in_order():
    req = "اعمل ريل ١٠ ثواني من c.mp4 و a.mp4"
    p = A.plan(files(), req)
    assert [c["path"].split("/")[-1] for c in p["cuts"]] == ["c.mp4", "a.mp4"]
    assert p["order"] == "named"


def test_naming_one_file_leaves_the_others_out():
    p = A.plan(files(), "ريل ٦ ثواني من b بس")
    assert [c["path"].split("/")[-1] for c in p["cuts"]] == ["b.mp4"]
    assert p["duration"] <= 6.05


def test_a_request_without_names_still_uses_everything():
    p = A.plan(files(), "ريل ٢١ ثانية")
    assert len(p["cuts"]) == 3 and p["order"] == "name"
