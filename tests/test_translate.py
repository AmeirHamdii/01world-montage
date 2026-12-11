import pytest

from o1montage import translate as TR


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setenv("O1M_TRANSLATE_FAKE", "1")
    TR._state.update({"downloading": False, "done": False, "error": "", "stage": "", "bytes": None})
    yield
    TR._state.update({"downloading": False, "done": False, "error": "", "stage": "", "bytes": None})


def test_nothing_is_downloaded_before_a_yes():
    st = TR.status()
    assert st["model"] is False and st["downloading"] is False
    assert TR.translate.__doc__ and "never downloads" in TR.translate.__doc__


def test_the_size_is_reported_in_words():
    s = TR.size()
    assert s["bytes"] > 100_000_000 and "ميجا" in s["label"]


def test_the_download_runs_in_the_background_and_finishes():
    st = TR.start()
    assert st["downloading"] is True
    assert TR.wait(10) is True
    st = TR.status()
    assert st["done"] is True and st["error"] == "" and st["downloading"] is False


def test_translate_waits_for_the_model():
    with pytest.raises(RuntimeError):
        TR.translate(["مرحبا"])


def test_translate_returns_one_line_per_line():
    TR.start()
    assert TR.wait(10)
    out = TR.translate(["مرحبا", "إزيك"])
    assert len(out) == 2 and out[0].startswith("[الإنجليزية]")
    assert TR.translate([]) == []


def test_size_is_free_once_the_model_is_there():
    TR.start()
    assert TR.wait(10)
    assert TR.size()["bytes"] == 0 and TR.size()["label"] == "متاحة أوفلاين"
