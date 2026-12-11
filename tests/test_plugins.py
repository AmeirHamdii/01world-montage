import pytest

from o1montage import timeline as T
from o1montage import plugins as P


def doc(tmp_path):
    src = tmp_path / "a.mp4"
    src.write_bytes(b"x")
    d = T.new(1080, 1920, 30)
    m = T.add_media(d, str(src), "video", 10.0)
    T.add_clip(d, "V1", m, 0.0, 0.0, 5.0)
    return d


def write(work, name, body):
    p = P.folder(work) / f"{name}.py"
    p.write_text(body, encoding="utf-8")
    return p


def test_a_plugin_is_listed_with_its_own_words(tmp_path):
    write(tmp_path, "markers", 'NAME = "علامات"\nDESCRIPTION = "يحط علامة"\ndef apply(doc):\n    T.add_marker(doc, 1.0, "بداية")\n')
    rows = P.list_plugins(tmp_path)
    assert len(rows) == 1 and rows[0]["name"] == "علامات" and rows[0]["error"] == ""


def test_running_a_plugin_changes_a_copy_and_leaves_the_original(tmp_path):
    write(tmp_path, "markers", 'def apply(doc):\n    doc["markers"].append({"t": 1.0, "label": "x", "color": "coral"})\n')
    d = doc(tmp_path)
    out = P.run(tmp_path, "markers", d)
    assert len(out["markers"]) == 1 and d["markers"] == []


def test_a_broken_plugin_is_reported_and_changes_nothing(tmp_path):
    write(tmp_path, "bad", 'def apply(doc):\n    raise RuntimeError("boom")\n')
    d = doc(tmp_path)
    with pytest.raises(RuntimeError):
        P.run(tmp_path, "bad", d)
    assert d["markers"] == []


def test_a_plugin_that_breaks_the_timeline_is_refused(tmp_path):
    write(tmp_path, "vandal", 'def apply(doc):\n    doc["clips"][0]["track"] = "V9"\n    return doc\n')
    d = doc(tmp_path)
    with pytest.raises(P.PluginError):
        P.run(tmp_path, "vandal", d)


def test_missing_plugin_and_missing_function(tmp_path):
    with pytest.raises(P.PluginError):
        P.run(tmp_path, "nope", doc(tmp_path))
    write(tmp_path, "empty", "NAME = 'x'\n")
    rows = P.list_plugins(tmp_path)
    assert rows[0]["error"]
