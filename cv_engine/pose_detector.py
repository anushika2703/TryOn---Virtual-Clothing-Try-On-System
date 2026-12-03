import os
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task")
LANDMARK_IDS = {
    "left_shoulder": 11,
    "right_shoulder": 12,

    "left_elbow": 13,
    "right_elbow": 14,

    "left_wrist": 15,
    "right_wrist": 16,

    "left_hip": 23,
    "right_hip": 24,
}
SKELETON_CONNECTIONS = [
    ("left_shoulder", "right_shoulder"), ("left_shoulder", "left_hip"),
    ("right_shoulder", "right_hip"), ("left_hip", "right_hip"),
    ("left_shoulder", "left_elbow"), ("right_shoulder", "right_elbow"),
]

class PoseDetector:
    """MediaPipe Tasks PoseLandmarker wrapper; returns pixel-space landmarks."""
    def __init__(self, model_path, min_detection_confidence=0.5, min_tracking_confidence=0.5):
        self.model_path = model_path
        self._ensure_model()
        options = vision.PoseLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self.landmarker = vision.PoseLandmarker.create_from_options(options)

    def _ensure_model(self):
        if os.path.isfile(self.model_path) and os.path.getsize(self.model_path) > 100_000:
            return
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        tmp = self.model_path + ".download"
        print("Downloading MediaPipe Pose Landmarker model (first run only)...")
        urllib.request.urlretrieve(MODEL_URL, tmp)
        os.replace(tmp, self.model_path)

    def detect(self, frame, visibility_threshold=0.4):
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        if not result.pose_landmarks:
            return None
        pose = result.pose_landmarks[0]
        points = {}
        for name, idx in LANDMARK_IDS.items():
            lm = pose[idx]
            visibility = float(getattr(lm, "visibility", 1.0))
            points[name] = (lm.x * w, lm.y * h, visibility)
        required_points = [
           "left_shoulder",
           "right_shoulder",
           "left_hip",
           "right_hip"
         ]

        if any(
           points[name][2] < visibility_threshold
           for name in required_points
        ):
         return None
        return points

    @staticmethod
    def draw_landmarks(frame, landmarks):
        out = frame.copy()
        for a, b in SKELETON_CONNECTIONS:
            if a in landmarks and b in landmarks:
                p1 = tuple(map(int, landmarks[a][:2]))
                p2 = tuple(map(int, landmarks[b][:2]))
                cv2.line(out, p1, p2, (205, 190, 150), 2, cv2.LINE_AA)
        for name, (x, y, _) in landmarks.items():
            color = (70, 220, 150) if "shoulder" in name or "hip" in name else (60, 180, 245)
            cv2.circle(out, (int(x), int(y)), 5, (20, 20, 20), -1, cv2.LINE_AA)
            cv2.circle(out, (int(x), int(y)), 3, color, -1, cv2.LINE_AA)
        return out
