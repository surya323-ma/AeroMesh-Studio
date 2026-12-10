# AeroMesh Studio
**Drone video in. 3D building out.** A web app that reconstructs a textured 3D building from a single drone video using classical photogrammetry (SIFT → Structure-from-Motion → Multi-View Stereo → TSDF mesh). No object detection, no generated imagery.

## Features
* Drag-and-drop upload with preview, validation and upload progress
* Background job queue, live stage stepper, progress bar and log, cancel/delete
* In-browser 3D viewer (three.js): mesh / dense / sparse layers, drone path, point size, auto-rotate, screenshot
* Downloads: PLY meshes & clouds, `cameras.json`, three explainer videos
* Built-in demo model, `/healthz`, optional upload token, Docker + Render blueprint, GitHub Actions CI

## Run locally
```bash
pip install -r requirements.txt     # FFmpeg must be on PATH for the videos
flask --app wsgi run --debug        # http://127.0.0.1:5000  (open "Live demo" without any upload)
```
CLI without the web UI: `python main.py my_clip.mp4 --work work --no-video`

## Project layout
```
app/        Flask app, job manager, templates, static JS/CSS, demo model
pipeline/   step1_frames … step5_mesh, step4b_fuse, render_video, runner
tests/      pytest suite          docs/   architecture + deployment
Dockerfile  render.yaml  .github/workflows/ci.yml
input/ output/ reconstruction/ data/   (empty folders kept with .gitkeep)
```
## Configuration (env vars)
`APP_NAME`, `APP_TAGLINE`, `DATA_DIR`, `UPLOAD_TOKEN`, `MAX_UPLOAD_MB`, `MAX_VIDEO_SECONDS`, `KEEP_JOBS`, `SECRET_KEY` (see `.env.example`).

## Deploy
See [docs/DEPLOY_RENDER.md](docs/DEPLOY_RENDER.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Limitations
Not metric (focal length assumed ~1050 px at 1600 px width) · forward flight gives little parallax so depth can smear · only multi-view-confirmed surfaces are meshed (holes are left on purpose) · no lens-distortion calibration · CPU only; a 15 s clip takes ~15–20 min.

See [NOTICE.md](NOTICE.md) for acknowledgements.
