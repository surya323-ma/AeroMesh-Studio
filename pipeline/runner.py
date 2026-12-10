"""Run the reconstruction stages as subprocesses inside a job work directory."""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Stage:
    key: str
    title: str
    desc: str
    cmd: tuple
    weight: float
    expected_lines: int = 0  # rough number of log lines, only used for progress hints


STAGES = (
    Stage("frames", "Frame selection", "Pick sharp, well-spaced frames from the video", ("step1_frames.py",), 0.05),
    Stage("features", "Feature matching", "SIFT keypoints + MAGSAC geometric verification", ("step2_features.py",), 0.15, 25),
    Stage("sfm", "Camera poses", "Incremental structure-from-motion + bundle adjustment", ("step3_sfm.py",), 0.25, 110),
    Stage("mvs", "Dense stereo", "Plane-sweep depth maps and multi-view fusion", ("step4_mvs.py",), 0.30, 40),
    Stage("fuse", "Cleanup", "Outlier removal, ground plane and building detection", ("step4b_fuse.py",), 0.03, 6),
    Stage("mesh", "Meshing", "TSDF fusion and marching cubes", ("step5_mesh.py",), 0.12, 3),
    Stage("render", "Videos", "Render the explainer videos", ("render_video.py", "all"), 0.10),
)


def stages_for(render: bool = True):
    st = [s for s in STAGES if render or s.key != "render"]
    tot = sum(s.weight for s in st)
    return [Stage(s.key, s.title, s.desc, s.cmd, s.weight / tot, s.expected_lines) for s in st]


def prepare_workdir(work: Path):
    for d in ("input", "output", "reconstruction/frames", "reconstruction/camera_poses",
              "reconstruction/point_cloud", "reconstruction/mesh"):
        (work / d).mkdir(parents=True, exist_ok=True)


def build_env(video: Path, brand: str):
    env = os.environ.copy()
    env.update(F0="1050", AEROMESH_VIDEO=str(video), AEROMESH_BRAND=brand,
               PYTHONPATH=str(PIPELINE_DIR), PYTHONUNBUFFERED="1", OMP_NUM_THREADS=env.get("OMP_NUM_THREADS", "2"))
    return env


def run_stage(stage: Stage, work: Path, env, on_line=None, on_proc=None) -> int:
    proc = subprocess.Popen([sys.executable, str(PIPELINE_DIR / stage.cmd[0]), *stage.cmd[1:]], cwd=work, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    if on_proc: on_proc(proc)
    for line in proc.stdout:
        if on_line: on_line(line.rstrip())
    return proc.wait()


def run_all(video, work, render=True, brand="AeroMesh Studio", on_stage=None, on_line=None,
            on_proc=None, should_stop=lambda: False):
    """Returns (ok, failed_stage_key | None)."""
    work = Path(work); prepare_workdir(work)
    env = build_env(Path(video).resolve(), brand)
    for i, st in enumerate(stages_for(render)):
        if should_stop(): return False, "cancelled"
        if on_stage: on_stage(i, st, "running")
        rc = run_stage(st, work, env, on_line, on_proc)
        if should_stop(): return False, "cancelled"
        if rc != 0:
            if on_stage: on_stage(i, st, "failed")
            return False, st.key
        if on_stage: on_stage(i, st, "done")
    return True, None
