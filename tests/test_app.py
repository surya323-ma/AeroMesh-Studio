import io

import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"DATA_DIR": str(tmp_path), "START_WORKER": False, "TESTING": True})
    return app.test_client()


def test_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/healthz").json["ok"] is True
    assert b"Live log" in client.get("/jobs/demo").data
    assert client.get("/jobs/nope").status_code == 404


def test_demo_job_and_files(client):
    j = client.get("/api/jobs/demo").json
    assert j["state"] == "done" and {"mesh", "dense", "sparse", "cameras"} <= set(j["available"])
    assert client.get("/files/demo/mesh").data.startswith(b"ply")
    assert client.get("/files/demo/../x").status_code == 404
    assert client.get("/files/demo/evil").status_code == 404


def test_upload_validation(client):
    assert client.post("/api/jobs", data={}).status_code == 400
    bad = {"video": (io.BytesIO(b"x"), "a.exe")}
    assert client.post("/api/jobs", data=bad, content_type="multipart/form-data").status_code == 400
    junk = {"video": (io.BytesIO(b"not a video"), "a.mp4")}
    r = client.post("/api/jobs", data=junk, content_type="multipart/form-data")
    assert r.status_code == 400 and "video" in r.json["error"].lower()


def test_valid_upload_queues(client, tmp_path):
    import cv2
    import numpy as np
    p = tmp_path / "t.mp4"
    w = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
    for i in range(80):
        w.write(np.full((48, 64, 3), i, np.uint8))
    w.release()
    r = client.post("/api/jobs", data={"video": (p.open("rb"), "t.mp4"), "name": "T"}, content_type="multipart/form-data")
    assert r.status_code == 201
    jid = r.json["id"]
    assert client.get(f"/api/jobs/{jid}").json["state"] == "queued"
    assert client.delete(f"/api/jobs/{jid}").status_code == 409  # queued jobs can't be deleted
    assert client.post(f"/api/jobs/{jid}/cancel").json["ok"] is True


def test_token_required(tmp_path):
    app = create_app({"DATA_DIR": str(tmp_path), "START_WORKER": False, "UPLOAD_TOKEN": "s3cret"})
    r = app.test_client().post("/api/jobs", data={"video": (io.BytesIO(b"x"), "a.mp4")}, content_type="multipart/form-data")
    assert r.status_code == 403
