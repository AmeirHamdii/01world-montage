"""M1: the editor page's timeline glue. The page may only ask for named engine operations, so these
tests drive the same calls the page makes and check the document the page then draws."""
import json
import subprocess

import pytest

from o1montage import timeline as T
from o1montage import timeline_ui as U
from o1montage.common import ffmpeg


def wav(p, seconds=2.0):
    subprocess.run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"sine=frequency=440:duration={seconds}", "-ar", "48000", str(p)], check=True)
    return p


def png(p):
    from PIL import Image
    Image.new("RGB", (64, 96), (20, 60, 70)).save(p)
    return p


def studio(tmp_path):
    return U.Studio(work=tmp_path)


def test_probe_reads_the_file_not_the_page(tmp_path):
    a = U.probe(wav(tmp_path / "tone.wav"), work=tmp_path)
    assert a["kind"] == "audio" and 1.9 < a["dur"] < 2.1 and a["audio"] is True
    i = U.probe(png(tmp_path / "still.png"), work=tmp_path)
    assert i["kind"] == "image" and i["dur"] == 0 and i["audio"] is False


def test_files_outside_the_project_and_home_are_refused(tmp_path):
    with pytest.raises(PermissionError):
        U.probe("/etc/hostname", work=tmp_path)
    with pytest.raises(FileNotFoundError):
        U.probe(str(tmp_path / "missing.wav"), work=tmp_path)


def test_edits_go_through_the_engine_and_undo_redo_work(tmp_path):
    s = studio(tmp_path)
    made = s.op("add_media", {"path": str(wav(tmp_path / "a.wav"))})
    mid = made["made"]["id"]
    assert made["doc"]["media"][mid]["kind"] == "audio"
    s.op("add_track", {"kind": "audio"})
    c = s.op("add_clip", {"track": "A1", "media": mid, "start": 0})["made"]
    assert s.state()["duration"] == pytest.approx(2.0, abs=0.02)
    r = s.op("split", {"cid": c, "t": 1.0})["made"]
    assert len(s.state()["doc"]["clips"]) == 2 and r
    s.undo()
    assert len(s.state()["doc"]["clips"]) == 1
    s.redo()
    assert len(s.state()["doc"]["clips"]) == 2
    s.op("delete", {"cid": c, "ripple": True})
    assert len(s.state()["doc"]["clips"]) == 1
    assert s.state()["doc"]["clips"][0]["start"] == pytest.approx(0.0, abs=1e-6)


def test_a_bad_edit_changes_nothing(tmp_path):
    s = studio(tmp_path)
    mid = s.op("add_media", {"path": str(wav(tmp_path / "a.wav"))})["made"]["id"]
    c = s.op("add_clip", {"track": "A1", "media": mid, "start": 0})["made"]
    before = json.dumps(s.state()["doc"], sort_keys=True)
    with pytest.raises(T.TimelineError):
        s.op("split", {"cid": c, "t": 99})          # outside the clip
    with pytest.raises(T.TimelineError):
        s.op("add_clip", {"track": "NOPE", "media": mid, "start": 0})
    with pytest.raises(ValueError):
        s.op("drop_everything", {})                  # not in the whitelist
    assert json.dumps(s.state()["doc"], sort_keys=True) == before


def test_save_open_and_the_recovery_copy(tmp_path):
    s = studio(tmp_path)
    mid = s.op("add_media", {"path": str(wav(tmp_path / "a.wav"))})["made"]["id"]
    s.op("add_clip", {"track": "A1", "media": mid, "start": 0})
    saved = s.save("first cut")
    assert saved["name"] == "first-cut" and saved["dirty"] is False
    assert [x["name"] for x in saved["saved"]] == ["first-cut"]
    # edit after saving, force the autosave, then open: the newer autosave is offered
    s.op("split", {"cid": s.state()["doc"]["clips"][0]["id"], "t": 0.8})
    T.autosave("first-cut", s.sess.doc, tmp_path)
    s2 = studio(tmp_path)
    st = s2.open("first-cut")
    assert len(st["doc"]["clips"]) == 1 and st["recovery"] is True
    rec = s2.take_recovery()
    assert len(rec["doc"]["clips"]) == 2 and rec["recovery"] is False


def test_versions_are_kept_and_can_be_restored(tmp_path):
    s = studio(tmp_path)
    mid = s.op("add_media", {"path": str(wav(tmp_path / "a.wav"))})["made"]["id"]
    s.op("add_clip", {"track": "A1", "media": mid, "start": 0})
    s.save("cut")
    s.op("split", {"cid": s.state()["doc"]["clips"][0]["id"], "t": 0.5})
    s.save("cut")
    vs = s.versions()
    assert len(vs) == 1
    back = s.restore(vs[0])
    assert len(back["doc"]["clips"]) == 1


def test_state_carries_what_the_page_draws(tmp_path):
    s = studio(tmp_path)
    mid = s.op("add_media", {"path": str(wav(tmp_path / "a.wav"))})["made"]["id"]
    s.op("add_clip", {"track": "A1", "media": mid, "start": 1.0})
    st = s.state()
    for k in ("name", "doc", "duration", "can_undo", "can_redo", "dirty", "history", "snap", "recovery", "saved"):
        assert k in st
    assert 1.0 in st["snap"] and st["duration"] == pytest.approx(3.0, abs=0.02)
