import hmac
import shutil
import tempfile
from pathlib import Path

import cv2
from flask import Blueprint, abort, jsonify, render_template, request, send_file
from flask import current_app as app

bp = Blueprint("main", __name__)


def _probe(path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened(): return None
    n, fps = int(cap.get(7)), cap.get(5) or 0
    meta = dict(w=int(cap.get(3)), h=int(cap.get(4)), fps=round(fps, 2), frames=n,
                seconds=round(n / fps, 1) if fps else 0)
    cap.release()
    return meta


def _err(msg, code=400):
    return jsonify(error=msg), code


@bp.get("/")
def index():
    return render_template("index.html", limits=dict(
        mb=app.config["MAX_CONTENT_LENGTH"] // 2**20, max_s=app.config["MAX_VIDEO_SECONDS"],
        min_s=app.config["MIN_VIDEO_SECONDS"]))


@bp.get("/jobs/<jid>")
def job_page(jid):
    st = app.jobs.get(jid)
    if not st: abort(404)
    return render_template("job.html", job=st)


@bp.get("/healthz")
def health():
    return jsonify(ok=True)


@bp.get("/api/jobs")
def api_list():
    return jsonify(jobs=app.jobs.list())


@bp.get("/api/jobs/<jid>")
def api_get(jid):
    st = app.jobs.get(jid)
    if not st: return _err("Job not found", 404)
    st["log"] = app.jobs.log_tail(jid)
    return jsonify(st)


@bp.post("/api/jobs")
def api_create():
    tok = app.config["UPLOAD_TOKEN"]
    if tok and not hmac.compare_digest(request.form.get("token", ""), tok):
        return _err("Invalid access token.", 403)
    f = request.files.get("video")
    if not f or not f.filename: return _err("Choose a video file first.")
    if Path(f.filename).suffix.lower() not in app.config["ALLOWED_EXT"]:
        return _err("Unsupported format. Use MP4, MOV, M4V, AVI, MKV or WEBM.")
    with tempfile.NamedTemporaryFile(suffix=Path(f.filename).suffix, delete=False) as tmp:
        f.save(tmp); tmp_path = Path(tmp.name)
    try:
        meta = _probe(tmp_path)
        if not meta: return _err("That file could not be read as a video.")
        if meta["seconds"] > app.config["MAX_VIDEO_SECONDS"]:
            return _err(f"Video is {meta['seconds']}s; the limit is {app.config['MAX_VIDEO_SECONDS']}s.")
        if meta["seconds"] < app.config["MIN_VIDEO_SECONDS"]:
            return _err("Video is too short. Use at least a few seconds of steady forward/orbit flight.")

        class _Saver:  # hands the already-saved temp upload to the job directory
            def save(self, dest):
                shutil.move(str(tmp_path), dest)
        st = app.jobs.create(_Saver(), request.form.get("name") or Path(f.filename).stem, meta,
                             render=request.form.get("render", "1") == "1", brand=request.form.get("brand", "").strip())
    finally:
        tmp_path.unlink(missing_ok=True)
    return jsonify(id=st["id"]), 201


@bp.post("/api/jobs/<jid>/cancel")
def api_cancel(jid):
    return jsonify(ok=app.jobs.cancel(jid))


@bp.delete("/api/jobs/<jid>")
def api_delete(jid):
    ok = app.jobs.delete(jid)
    return (jsonify(ok=True), 200) if ok else _err("Cannot delete this job.", 409)


@bp.get("/files/<jid>/<kind>")
def files(jid, kind):
    path, dl = app.jobs.artifact(jid, kind)
    if not path: abort(404)
    return send_file(path, as_attachment=request.args.get("dl") == "1",
                     download_name=f"{jid}_{dl}", conditional=True, max_age=60)


@bp.errorhandler(413)
def too_big(_):
    return _err(f"File too large (limit {app.config['MAX_CONTENT_LENGTH'] // 2**20} MB).", 413)
