import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Config:
    APP_NAME = os.environ.get("APP_NAME", "AeroMesh Studio")
    APP_TAGLINE = os.environ.get("APP_TAGLINE", "Drone video in. 3D building out.")
    DATA_DIR = os.environ.get("DATA_DIR", str(ROOT / "data"))
    PIPELINE_DIR = str(ROOT / "pipeline")
    DEMO_DIR = str(ROOT / "app" / "demo")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "400")) * 1024 * 1024
    MAX_VIDEO_SECONDS = int(os.environ.get("MAX_VIDEO_SECONDS", "40"))
    MIN_VIDEO_SECONDS = 4
    UPLOAD_TOKEN = os.environ.get("UPLOAD_TOKEN", "")  # empty = open uploads
    ALLOWED_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
    KEEP_JOBS = int(os.environ.get("KEEP_JOBS", "10"))
    START_WORKER = True
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
