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


def test_the_size_is_reported_in_words(monkeypatch):
    monkeypatch.setattr(TR, "installed", lambda: False)
    monkeypatch.setattr(TR, "_engine_bytes", lambda: 30_000_000)
    monkeypatch.setattr(TR, "_model_bytes", lambda a, b: 81_869_670)
    s = TR.size()
    assert s["bytes"] == 111_869_670 and s["label"] == "112 ميجا"
    assert s["engine"] == 30_000_000 and s["model"] == 81_869_670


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


def test_the_engine_size_is_one_wheel_not_every_build(monkeypatch):
    """PyPI lists a wheel per platform; the size shown must be the one this machine would take."""
    plat, cp, cp_major, abi3, py3 = TR._platform_tags()
    fake_files = {"urls": [
        {"filename": f"x-1.0-{cp}-{cp}-{plat}_2_17_x86_64.whl", "size": 28_000_000},
        {"filename": "x-1.0-cp315-cp315-win_amd64.whl", "size": 9_000_000},
        {"filename": "x-1.0-py3-none-any.whl", "size": 40_000},
    ]}

    class R:
        def __init__(self, b): self.b = b
        def read(self): return self.b
        def __enter__(self): return self
        def __exit__(self, *a): return False

    monkeypatch.setattr(TR.urllib.request, "urlopen", lambda *a, **k: R(__import__("json").dumps(fake_files).encode()))
    assert TR._wheel_bytes("x") == 28_000_000
