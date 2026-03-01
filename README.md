# Ballet Pose Analyzer

AI-powered ballet pose estimation and feedback web app using [MediaPipe](https://developers.google.com/mediapipe) and Flask.

![Ballet Pose Analyzer](ballet.png)

## Features

- Upload a **photo** (JPG/PNG) or short **video** (MP4, ≤10s) of a dancer
- Detects body landmarks with MediaPipe Pose
- Scores 6 ballet-specific metrics:
  - **Posture & Alignment** — vertical stack of shoulders, hips, and ankles
  - **Turnout** — external hip rotation via ankle/hip width ratio
  - **Arm Position (Port de bras)** — arm symmetry and elbow curve
  - **Leg Extension** — hip–knee–ankle angle on each side
  - **Head Position** — centering over shoulders
  - **Balance** — lateral weight distribution
- Overall score (0–100) with letter grade (A–D)
- Actionable improvement suggestions
- For videos: consistency score and frames-analyzed stats
- Clean, dark ballet-inspired UI — no external CSS frameworks

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Pose estimation | MediaPipe 0.10.9 (`solutions.pose`) |
| Backend | Python 3.11, Flask 3, Flask-CORS |
| Video/image I/O | OpenCV (headless) |
| Frontend | Vanilla HTML/CSS/JS |
| Tests | pytest + requests |

## Quick Start

```bash
# 1. Clone
git clone https://github.com/JasonW2022/ballet-estimate.git
cd ballet-estimate

# 2. Create venv with Python 3.11
python3.11 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run
python app.py
```

Open [http://localhost:5001](http://localhost:5001) in your browser.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serve frontend |
| `GET` | `/health` | Health check |
| `POST` | `/analyze/image` | Analyze a photo (`file` field, JPG/PNG ≤5 MB) |
| `POST` | `/analyze/video` | Analyze a video (`file` field, MP4 ≤10 MB, ≤10s) |

### Example

```bash
curl -X POST http://localhost:5001/analyze/image \
  -F "file=@ballet.png" | python3 -m json.tool
```

## Running Tests

```bash
# Start the server first, then:
venv/bin/pytest tests/ -v

# Or use the convenience script:
./run_tests.sh
```

17 tests — 8 unit tests (`test_analyzer.py`) + 9 API integration tests (`test_api.py`).

## Project Structure

```
ballet_estimate/
├── app.py                 # Flask backend
├── ballet_analyzer.py     # MediaPipe pose analysis + feedback logic
├── requirements.txt
├── run_tests.sh
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── tests/
    ├── test_api.py
    └── test_analyzer.py
```

## Notes

- Uses `opencv-python-headless` to avoid display dependency issues on macOS servers
- MediaPipe is pinned to `==0.10.9` in `requirements.txt` — newer versions (0.10.14+) removed the `solutions` API used by this app
- Runs natively on Apple Silicon (M-series) via ARM wheels
