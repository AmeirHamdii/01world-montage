"""An export queue: several renders of one timeline, run one after another.

Each job keeps a snapshot of the timeline as it was when it was added, so editing the
timeline afterwards does not change what a queued job renders. Nothing here runs unless
the user presses the button, and a single render still behaves exactly as before.
"""
from __future__ import annotations

import copy
import threading
import time
from pathlib import Path


class QueueError(Exception):
    """The queue was asked to do something it cannot do."""


class ExportQueue:
    def __init__(self, work):
        self.work = Path(work)
        self._lock = threading.Lock()
        self.jobs: list[dict] = []
        self._thread: threading.Thread | None = None

    # ---- adding ----
    def add(self, doc: dict, name: str = "", out: str | None = None, settings: dict | None = None) -> dict:
        """Queue one render. The timeline is copied now, so later edits do not leak into it."""
        with self._lock:
            n = len(self.jobs) + 1
            job = {
                "id": f"q{n}-{int(time.time() * 1000)}",
                "name": (name or f"تصدير {n}").strip(),
                "status": "queued",
                "output": str(out) if out else "",
                "error": "",
                "settings": dict(settings or {}),
                "doc": copy.deepcopy(doc),
            }
            self.jobs.append(job)
            return self.public(job)

    def clear(self) -> list:
        with self._lock:
            if self.running():
                raise QueueError("الطابور شغال، استنى يخلص")
            self.jobs = []
            return []

    # ---- reading ----
    def public(self, job: dict) -> dict:
        return {k: v for k, v in job.items() if k not in ("doc",)}

    def list(self) -> list:
        with self._lock:
            return [self.public(j) for j in self.jobs]

    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # ---- running ----
    def run(self, render=None) -> dict:
        """Start the queued jobs in order on a background thread. Returns the queue as it now stands."""
        if render is None:
            from . import timeline_render as R
            render = R.render
        with self._lock:
            if self.running():
                raise QueueError("الطابور شغال بالفعل")
            todo = [j for j in self.jobs if j["status"] in ("queued", "error")]
            if not todo:
                raise QueueError("مفيش حاجة في الطابور")
            for j in todo:
                j["status"] = "queued"
                j["error"] = ""
        self._thread = threading.Thread(target=self._run_all, args=(todo, render), daemon=True)
        self._thread.start()
        return {"jobs": self.list()}

    def _run_all(self, todo, render):
        from . import export_settings as ES
        for job in todo:
            job["status"] = "running"
            job["started"] = time.time()
            out = Path(job["output"]) if job["output"] else self.work / "renders" / f"{job['id']}.mp4"
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                render(ES.doc_for(job["doc"], job.get("settings")), out)
                job["output"] = str(out)
                job["status"] = "done"
            except Exception as e:  # one bad job must not stop the rest
                job["error"] = f"{type(e).__name__}: {e}"
                job["status"] = "error"
            job["finished"] = time.time()
            job.pop("doc", None)

    def wait(self, timeout: float = 120.0) -> bool:
        t = self._thread
        if t:
            t.join(timeout)
            return not t.is_alive()
        return True
