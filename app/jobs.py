"""Job storage + a single background worker (reconstruction is CPU/RAM heavy, so one at a time)."""
from __future__ import annotations

import json
import queue
import shutil
import threading
import time
import uuid
from pathlib import Path

from pipeline import runner

ARTIFACTS = {
    "sparse": ("reconstruction/point_cloud/sparse_point_cloud.ply", "sparse_point_cloud.ply"),
    "dense": ("reconstruction/point_cloud/dense_point_cloud.ply", "dense_point_cloud.ply"),
    "mesh": ("reconstruction/mesh/building_mesh.ply", "building_mesh.ply"),
    "cameras": ("reconstruction/camera_poses/cameras.json", "cameras.json"),
    "video_main": ("output/3d_building_reconstruction.mp4", "3d_building_reconstruction.mp4"),
    "video_sparse": ("output/sparse_point_cloud.mp4", "sparse_point_cloud.mp4"),
    "video_dense": ("output/dense_reconstruction.mp4", "dense_reconstruction.mp4"),
}
DEMO_ID = "demo"


def now():
    return time.time()


class JobManager:
    def __init__(self, data_dir, demo_dir, start_worker=True, keep=10):
        self.root = Path(data_dir) / "jobs"
        self.root.mkdir(parents=True, exist_ok=True)
        self.demo = Path(demo_dir)
        self.keep = keep
        self.q: queue.Queue = queue.Queue()
        self.lock = threading.RLock()
        self.procs: dict = {}
        self.cancelled: set = set()
        self._recover()
        if start_worker:
            threading.Thread(target=self._worker, daemon=True, name="job-worker").start()

    # ---------- persistence ----------
    def _dir(self, jid): return self.root / jid
    def _status_file(self, jid): return self._dir(jid) / "status.json"

    def _write(self, st):
        with self.lock:
            tmp = self._status_file(st["id"]).with_suffix(".tmp")
            tmp.write_text(json.dumps(st))
            tmp.replace(self._status_file(st["id"]))

    def _read(self, jid):
        try:
            return json.loads(self._status_file(jid).read_text())
        except (OSError, ValueError):
            return None

    def _update(self, jid, **kw):
        with self.lock:
            st = self._read(jid)
            if st is None: return None
            st.update(kw, updated=now())
            self._write(st)
            return st

    def _recover(self):
        for d in sorted(self.root.iterdir()) if self.root.exists() else []:
            st = self._read(d.name)
            if not st: continue
            if st["state"] == "running":
                self._update(d.name, state="failed", error="Server restarted while this job was running.")
            elif st["state"] == "queued":
                self.q.put(d.name)

    # ---------- public api ----------
    def demo_status(self):
        have = {k: (self.demo / v[1]).exists() for k, v in ARTIFACTS.items()}
        return dict(id=DEMO_ID, name="Sample building (demo)", state="done", progress=1.0, created=0, updated=0,
                    stage=None, stages=[], error=None, available=[k for k, ok in have.items() if ok],
                    video=None, options={}, demo=True)

    def create(self, video_file, name, meta, render=True, brand=""):
        jid = uuid.uuid4().hex[:10]
        d = self._dir(jid)
        (d / "input").mkdir(parents=True)
        video_file.save(d / "input" / "original_drone.mp4")
        stages = [dict(key=s.key, title=s.title, desc=s.desc, state="pending", secs=None)
                  for s in runner.stages_for(render)]
        st = dict(id=jid, name=name[:80] or "Untitled", state="queued", progress=0.0, created=now(), updated=now(),
                  stage=None, stages=stages, error=None, video=meta, available=[],
                  options=dict(render=render, brand=brand[:40] or "AeroMesh Studio"), demo=False)
        self._write(st)
        self.q.put(jid)
        self._prune()
        return st

    def get(self, jid):
        if jid == DEMO_ID: return self.demo_status()
        st = self._read(jid)
        if st:
            st["available"] = [k for k, (rel, _) in ARTIFACTS.items() if (self._dir(jid) / rel).exists()]
        return st

    def list(self):
        out = [self.get(d.name) for d in self.root.iterdir() if d.is_dir()]
        out = [s for s in out if s]
        out.sort(key=lambda s: s["created"], reverse=True)
        return [self.demo_status()] + out

    def artifact(self, jid, kind):
        if kind not in ARTIFACTS: return None, None
        rel, dl = ARTIFACTS[kind]
        p = (self.demo / dl) if jid == DEMO_ID else (self._dir(jid) / rel)
        return (p, dl) if p.exists() else (None, None)

    def log_tail(self, jid, n=80):
        p = self._dir(jid) / "job.log"
        if jid == DEMO_ID or not p.exists(): return []
        with open(p, "rb") as fh:
            fh.seek(0, 2); size = fh.tell(); fh.seek(max(0, size - 12000))
            return fh.read().decode("utf-8", "replace").splitlines()[-n:]

    def cancel(self, jid):
        with self.lock:
            st = self._read(jid)
            if not st or st["state"] not in ("queued", "running"): return False
            self.cancelled.add(jid)
            p = self.procs.get(jid)
            if p and p.poll() is None: p.terminate()
            if st["state"] == "queued": self._update(jid, state="cancelled")
            return True

    def delete(self, jid):
        if jid == DEMO_ID: return False
        st = self._read(jid)
        if not st or st["state"] in ("queued", "running"): return False
        shutil.rmtree(self._dir(jid), ignore_errors=True)
        return True

    def _prune(self):
        done = [s for s in self.list() if not s.get("demo") and s["state"] not in ("queued", "running")]
        for s in done[self.keep:]:
            shutil.rmtree(self._dir(s["id"]), ignore_errors=True)

    # ---------- worker ----------
    def _worker(self):
        while True:
            jid = self.q.get()
            st = self._read(jid)
            if not st or st["state"] != "queued" or jid in self.cancelled: continue
            try:
                self._run(jid, st)
            except Exception as e:  # never let the worker die
                self._update(jid, state="failed", error=f"Internal error: {e}")

    def _run(self, jid, st):
        work = self._dir(jid)
        opts = st["options"]
        stages = st["stages"]
        weights = [s.weight for s in runner.stages_for(opts["render"])]
        exp = [s.expected_lines for s in runner.stages_for(opts["render"])]
        log = open(work / "job.log", "a", buffering=1)
        self._update(jid, state="running")
        cur = {"i": 0, "n": 0, "t0": now()}

        def on_stage(i, s, state):
            stages[i]["state"] = state
            if state == "running":
                cur.update(i=i, n=0, t0=now()); log.write(f">> {s.title}\n")
            else:
                stages[i]["secs"] = round(now() - cur["t0"], 1)
            done = sum(weights[:i]) + (weights[i] if state == "done" else 0)
            self._update(jid, stages=stages, stage=s.key, progress=round(done, 4))

        def on_line(line):
            log.write(line + "\n"); cur["n"] += 1
            i = cur["i"]
            if exp[i] and cur["n"] % 3 == 0:
                frac = min(0.95, cur["n"] / exp[i])
                self._update(jid, progress=round(sum(weights[:i]) + weights[i] * frac, 4))

        ok, bad = runner.run_all(work / "input" / "original_drone.mp4", work, render=opts["render"],
                                 brand=opts["brand"], on_stage=on_stage, on_line=on_line,
                                 on_proc=lambda p: self.procs.__setitem__(jid, p),
                                 should_stop=lambda: jid in self.cancelled)
        log.close(); self.procs.pop(jid, None)
        if ok:
            self._update(jid, state="done", progress=1.0, error=None)
        elif bad == "cancelled":
            self._update(jid, state="cancelled", error=None)
        else:
            title = next((s["title"] for s in stages if s["key"] == bad), bad)
            self._update(jid, state="failed",
                         error=f"Stage '{title}' failed. Common cause: too little camera motion or overlap in the video.")
