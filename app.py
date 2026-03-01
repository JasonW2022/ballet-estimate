"""Ballet Pose Estimation — Flask backend."""

import os
import uuid

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from ballet_analyzer import BalletAnalyzer

# ---------------------------------------------------------------------------
# App configuration
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
STATIC_DIR = os.path.join(BASE_DIR, "static")

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__, static_folder=STATIC_DIR)
CORS(app)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB global max

IMAGE_EXTENSIONS = {"jpg", "jpeg", "png"}
VIDEO_EXTENSIONS = {"mp4"}
IMAGE_SIZE_LIMIT = 5 * 1024 * 1024   # 5 MB
VIDEO_SIZE_LIMIT = 10 * 1024 * 1024  # 10 MB
VIDEO_DURATION_LIMIT = 10            # seconds


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "mediapipe": "loaded"})


@app.route("/analyze/image", methods=["POST"])
def analyze_image():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "No file selected."}), 400

    ext = _extension(f.filename)
    if ext not in IMAGE_EXTENSIONS:
        return jsonify({"error": f"Invalid file type '{ext}'. Accepted: jpg, jpeg, png."}), 400

    content = f.read()
    if len(content) > IMAGE_SIZE_LIMIT:
        return jsonify({"error": "Image exceeds 5 MB limit."}), 400

    filepath = _save_bytes(content, ext)
    try:
        result = BalletAnalyzer().analyze_image(filepath)
    except Exception as exc:
        return jsonify({"error": f"Analysis failed: {exc}"}), 500
    finally:
        _remove(filepath)

    return jsonify(result)


@app.route("/analyze/video", methods=["POST"])
def analyze_video():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    f = request.files["file"]
    if not f.filename:
        return jsonify({"error": "No file selected."}), 400

    ext = _extension(f.filename)
    if ext not in VIDEO_EXTENSIONS:
        return jsonify({"error": f"Invalid file type '{ext}'. Accepted: mp4."}), 400

    content = f.read()
    if len(content) > VIDEO_SIZE_LIMIT:
        return jsonify({"error": "Video exceeds 10 MB limit."}), 400

    filepath = _save_bytes(content, ext)
    try:
        import cv2  # local import to keep top-level clean

        cap = cv2.VideoCapture(filepath)
        if not cap.isOpened():
            _remove(filepath)
            return jsonify({"error": "Could not open video file."}), 400

        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        cap.release()

        duration = frame_count / fps if fps > 0 else 0
        if duration > VIDEO_DURATION_LIMIT:
            _remove(filepath)
            return jsonify({"error": f"Video is {duration:.1f}s long; maximum is {VIDEO_DURATION_LIMIT}s."}), 400

        result = BalletAnalyzer().analyze_video(filepath)
    except Exception as exc:
        return jsonify({"error": f"Analysis failed: {exc}"}), 500
    finally:
        _remove(filepath)

    return jsonify(result)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def _save_bytes(data: bytes, ext: str) -> str:
    name = f"{uuid.uuid4().hex}.{ext}"
    path = os.path.join(UPLOAD_DIR, name)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def _remove(path: str):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
