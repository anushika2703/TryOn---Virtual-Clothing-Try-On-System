import os, time
from flask import Flask, jsonify, render_template, request
from cv_engine.garment_assets import ensure_sample_garments
from cv_engine.garment_overlay import GarmentOverlayEngine
from cv_engine.image_processor import ImageProcessor
from cv_engine.optimizer import FrameOptimizer
from cv_engine.pose_detector import PoseDetector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

garments_dir = os.path.join(BASE_DIR, "static", "garments")
model_path = os.path.join(BASE_DIR, "models", "pose_landmarker_lite.task")
GARMENTS = ensure_sample_garments(garments_dir)
GARMENT_MAP = {g["id"]: g["file"] for g in GARMENTS}

# Lazy initialization keeps the landing page available if the model is still downloading.
pose_detector = None
pose_error = None
optimizer = FrameOptimizer(max_width=640, smoothing_alpha=0.45, max_missed_frames=8)
overlay_engine = GarmentOverlayEngine(garments_dir)

def get_detector():
    global pose_detector, pose_error
    if pose_detector is None:
        try:
            pose_detector = PoseDetector(model_path=model_path)
            pose_error = None
        except Exception as exc:
            pose_error = str(exc)
            raise
    return pose_detector

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "pose_ready": pose_detector is not None, "pose_error": pose_error})

@app.get("/api/garments")
def get_garments():
    return jsonify({"garments": GARMENTS})

@app.post("/api/reset")
def reset_state():
    optimizer.reset()
    return jsonify({"status": "reset"})

@app.post("/api/process_frame")
def process_frame():
    started = time.perf_counter()
    payload = request.get_json(silent=True) or {}
    frame = ImageProcessor.decode_base64_image(payload.get("image", ""))
    if frame is None:
        return jsonify({"error": "Invalid or missing image. Please upload a JPG or PNG."}), 400
    frame = optimizer.resize_for_processing(frame)
    is_static = bool(payload.get("is_static", False))
    if is_static:
        optimizer.reset()
    try:
        detector = get_detector()
        raw = detector.detect(frame)
        landmarks, cached = optimizer.stabilize_landmarks(raw)
        output = frame.copy()
        garment_id = payload.get("garment_id")
        if landmarks and garment_id in GARMENT_MAP:
            output = overlay_engine.apply_garment(
                output, landmarks, GARMENT_MAP[garment_id],
                scale_adjust=float(payload.get("scale", 1.0))
            )
        if landmarks and bool(payload.get("show_landmarks", True)):
            output = detector.draw_landmarks(output, landmarks)
        encoded = ImageProcessor.encode_base64_jpeg(output, quality=82)
        return jsonify({
            "image": encoded, "detected": landmarks is not None,
            "cached_pose": cached,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "message": "Pose detected" if landmarks else "Move into view and show your shoulders"
        })
    except Exception as exc:
        app.logger.exception("Frame processing failed")
        return jsonify({"error": f"Pose processing failed: {exc}"}), 503

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
