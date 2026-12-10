import copy
import time

import pytest

from o1montage import timeline as T
from o1montage.export_queue import ExportQueue, QueueError


def doc(marker="أ"):
    d = T.new(160, 120, 10)
    d["marker"] = marker  # a fake renderer reads this back, so we can see which snapshot ran
    return d


def test_add_keeps_a_snapshot_and_reports_status(tmp_path):
    q = ExportQueue(tmp_path)
    d = doc()
    j1 = q.add(d, "ريل 1")
    assert j1["name"] == "ريل 1" and j1["status"] == "queued"
    assert "doc" not in j1
    d["marker"] = "بعد التعديل"  # a later edit must not reach the queued job
    q.add(d, "ريل 2")
    seen = []
    q.run(render=lambda dd, o: seen.append(dd["marker"]))
    assert q.wait(10)
    assert seen == ["أ", "بعد التعديل"], "كل تصدير بيرندر اللقطة اللي اتضاف بيها"


def test_jobs_run_in_order_with_their_own_output(tmp_path):
    q = ExportQueue(tmp_path)
    seen = []

    def render(d, out):
        seen.append((d["marker"], str(out)))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"x")

    q.add(doc(), "أ", out=str(tmp_path / "a.mp4"))
    q.add(doc(), "ب", out=str(tmp_path / "b.mp4"))
    q.run(render=render)
    assert q.wait(10)
    assert seen == [("أ", str(tmp_path / "a.mp4")), ("أ", str(tmp_path / "b.mp4"))]
    jobs = q.list()
    assert [j["status"] for j in jobs] == ["done", "done"]
    assert jobs[1]["output"].endswith("b.mp4")


def test_a_failed_job_does_not_stop_the_next(tmp_path):
    q = ExportQueue(tmp_path)

    def render(d, out):
        if "bad" in str(out):
            raise RuntimeError("boom")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"x")

    q.add(doc(), "وحش", out=str(tmp_path / "bad.mp4"))
    q.add(doc(), "كويس", out=str(tmp_path / "good.mp4"))
    q.run(render=render)
    assert q.wait(10)
    jobs = q.list()
    assert jobs[0]["status"] == "error" and "boom" in jobs[0]["error"]
    assert jobs[1]["status"] == "done"


def test_empty_queue_and_clearing(tmp_path):
    q = ExportQueue(tmp_path)
    with pytest.raises(QueueError):
        q.run(render=lambda d, o: None)
    q.add(doc(), "x")
    assert q.clear() == [] and q.list() == []
