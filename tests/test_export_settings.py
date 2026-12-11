import pytest

from o1montage import timeline as T
from o1montage import export_settings as ES


def doc(w=1080, h=1920):
    return T.new(w, h, 30)


def test_native_changes_nothing(tmp_path):
    d = doc()
    st = ES.resolve(d, "native")
    assert (st["w"], st["h"], st["fps"], st["crf"]) == (1080, 1920, 30.0, 20)
    assert st["enlarged"] is False
    assert ES.doc_for(d, st)["settings"]["w"] == 1080


def test_k4_matches_the_project_orientation():
    v = ES.resolve(doc(1080, 1920), "k4")
    assert (v["w"], v["h"]) == (2160, 3840) and v["enlarged"] is True
    h = ES.resolve(doc(1920, 1080), "k4")
    assert (h["w"], h["h"]) == (3840, 2160)


def test_k4_doc_renders_at_k4_without_touching_the_project():
    d = doc()
    before = (d["settings"]["w"], d["settings"]["h"])
    st = ES.resolve(d, "k4")
    out = ES.doc_for(d, st)
    assert (out["settings"]["w"], out["settings"]["h"]) == (2160, 3840)
    assert (d["settings"]["w"], d["settings"]["h"]) == before, "المشروع الأصلي ميتغيّرش"


def test_fps_and_crf_overrides_and_bad_preset():
    d = doc()
    st = ES.resolve(d, "k4", fps=25, crf=18)
    assert st["fps"] == 25.0 and st["crf"] == 18
    assert ES.doc_for(d, st)["settings"]["fps"] == 25.0
    with pytest.raises(ValueError):
        ES.resolve(d, "8k")
