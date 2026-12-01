# ATELIER AI — Virtual Try-On Studio

A locally runnable fashion-tech web application using **Flask, MediaPipe PoseLandmarker, OpenCV and NumPy**. It supports live webcam frames and uploaded photographs, detects body landmarks, smooths pose coordinates, and maps transparent sample garments to the torso using perspective transformation.

> **Important scope note:** this is a 2D geometric garment-overlay prototype. It is not 3D cloth simulation, size prediction, or photorealistic virtual fitting.

## Features

- Responsive editorial-style landing page and fitting-room interface.
- Webcam input through the browser's `getUserMedia` API.
- JPG/PNG/WebP upload fallback.
- Real MediaPipe PoseLandmarker inference (33 landmarks; key shoulders, elbows and hips extracted).
- OpenCV perspective warp (`cv2.warpPerspective`) and vectorized alpha blending.
- EMA landmark smoothing and a short missed-detection grace period.
- Frame downscaling, browser-side request throttling and an in-flight request lock.
- Four transparent sample garment PNGs generated automatically.
- No paid APIs or external AI services. The MediaPipe model is downloaded once on first backend use.

## Requirements

- Python 3.10 or 3.11 recommended.
- A modern browser.
- Webcam access requires `http://localhost` / `http://127.0.0.1` or HTTPS.
- Internet access is needed only on first model download (unless you place the model file manually).

## Setup (Windows PowerShell)

```powershell
# 1. Extract the ZIP and open the project folder
cd atelier_ai_virtual_tryon

# 2. Create a virtual environment
py -3.11 -m venv .venv

# 3. Activate it
.\.venv\Scripts\Activate.ps1

# 4. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 5. Start the website
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

If PowerShell blocks activation, run this once in that terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Setup (macOS / Linux)

```bash
cd atelier_ai_virtual_tryon
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**.

## First launch

The backend lazily downloads `pose_landmarker_lite.task` into `models/` when the first frame is processed. It also creates the four sample garment assets in `static/garments/`. Keep the terminal open while using the site.

## Project structure

```text
atelier_ai_virtual_tryon/
├── app.py
├── requirements.txt
├── README.md
├── cv_engine/
│   ├── __init__.py
│   ├── pose_detector.py
│   ├── optimizer.py
│   ├── image_processor.py
│   ├── garment_overlay.py
│   └── garment_assets.py
├── models/                  # model is downloaded here on first inference
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    ├── js/app.js
    └── garments/            # sample transparent PNGs generated at startup
```

## Add your own garments

1. Add a transparent-background PNG to `static/garments/`.
2. Register the file and metadata in `CATALOG` inside `cv_engine/garment_assets.py`.
3. Restart the Flask app.

Garment images should show the garment front-facing, with the collar near the top and hem near the bottom. The overlay uses a four-corner perspective warp, so transparent PNG assets work best.

## Troubleshooting

- **Camera permission error:** allow camera access in the browser and use localhost; otherwise use Upload photo.
- **No pose detected:** stand far enough back for both shoulders to be visible; use even lighting and avoid cropping the upper torso.
- **Model download fails:** check internet access, then retry. You can manually download the MediaPipe Pose Landmarker Lite `.task` model from the official MediaPipe model hosting URL referenced in `cv_engine/pose_detector.py` and place it at `models/pose_landmarker_lite.task`.
- **Dependency installation issues:** use Python 3.10 or 3.11 in a fresh virtual environment.

## API

- `GET /api/health` — application/model status.
- `GET /api/garments` — sample garment catalogue.
- `POST /api/process_frame` — JSON body containing `image` (data URL), optional `garment_id`, `show_landmarks`, `scale`, and `is_static`.
- `POST /api/reset` — clears temporal landmark smoothing state.

## Privacy

The app does not save uploaded photos or camera frames to disk. Frames are sent to the local Flask process for inference and returned to the browser. Avoid exposing the development server to a public network.
