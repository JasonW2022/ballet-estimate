"""API integration tests for the Ballet Pose Analyzer."""

import io
import os

import pytest
import requests

BASE_URL = "http://127.0.0.1:5001"
TEST_IMAGE = os.path.expanduser(
    "~/Documents/WorkSpace/scripts/ballet_estimate/ballet.png"
)
TEST_VIDEO = os.path.expanduser(
    "~/Documents/WorkSpace/scripts/ballet_estimate/10s.mp4"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _post_image(filepath, filename=None):
    name = filename or os.path.basename(filepath)
    with open(filepath, "rb") as f:
        return requests.post(
            f"{BASE_URL}/analyze/image",
            files={"file": (name, f, "image/png")},
            timeout=60,
        )


def _post_video(filepath, filename=None):
    name = filename or os.path.basename(filepath)
    with open(filepath, "rb") as f:
        return requests.post(
            f"{BASE_URL}/analyze/video",
            files={"file": (name, f, "video/mp4")},
            timeout=120,
        )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_health_check():
    resp = requests.get(f"{BASE_URL}/health", timeout=10)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"


def test_image_upload_success():
    resp = _post_image(TEST_IMAGE)
    assert resp.status_code == 200
    data = resp.json()
    assert "detected" in data


def test_image_response_structure():
    resp = _post_image(TEST_IMAGE)
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data
    assert "feedback" in data
    assert "suggestions" in data


def test_image_score_range():
    resp = _post_image(TEST_IMAGE)
    assert resp.status_code == 200
    score = resp.json().get("score", -1)
    assert 0 <= score <= 100


def test_video_upload_success():
    resp = _post_video(TEST_VIDEO)
    assert resp.status_code == 200
    data = resp.json()
    assert "detected" in data


def test_video_response_structure():
    resp = _post_video(TEST_VIDEO)
    assert resp.status_code == 200
    data = resp.json()
    assert "frame_count" in data
    assert "consistency" in data
    assert "feedback" in data


def test_image_size_limit():
    """A synthetic 6 MB file should be rejected with 400."""
    dummy = io.BytesIO(b"X" * (6 * 1024 * 1024))
    resp = requests.post(
        f"{BASE_URL}/analyze/image",
        files={"file": ("big.jpg", dummy, "image/jpeg")},
        timeout=30,
    )
    assert resp.status_code == 400


def test_invalid_file_type():
    """A .txt file should be rejected with 400."""
    dummy = io.BytesIO(b"not an image")
    resp = requests.post(
        f"{BASE_URL}/analyze/image",
        files={"file": ("notes.txt", dummy, "text/plain")},
        timeout=10,
    )
    assert resp.status_code == 400


def test_no_file_uploaded():
    """POST with no file field should return 400."""
    resp = requests.post(f"{BASE_URL}/analyze/image", timeout=10)
    assert resp.status_code == 400
