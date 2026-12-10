# Architecture
```
browser ──upload──▶ Flask (app/routes.py) ──▶ JobManager (app/jobs.py, 1 worker thread)
   ▲                                              │ subprocess per stage, cwd = data/jobs/<id>/
   │ poll /api/jobs/<id> (2.5 s)                  ▼
   └──── three.js viewer ◀── /files/<id>/<kind>   pipeline/runner.py → step1 … step5, render_video
```
* **Stages** (weights drive the progress bar): frames → features → sfm → mvs → fuse (step4b) → mesh → render.
* **Job dir**: `input/original_drone.mp4`, `reconstruction/**` (frames, pickles, PLY, cameras.json), `output/*.mp4`, `status.json`, `job.log`.
* **Restart safety**: status is persisted; running jobs become `failed`, queued jobs are re-queued on boot.
* **Scale invariance**: step4b writes `slab_rad.pkl`; step5 scales voxel size and truncation from it, so non-metric scenes mesh correctly.
* **Limits**: one job at a time, upload size/duration caps, optional `UPLOAD_TOKEN`.
