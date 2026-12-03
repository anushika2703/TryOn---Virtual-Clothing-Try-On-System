#garnment_overlay.py

import os
import cv2
import numpy as np
from .image_processor import ImageProcessor

class GarmentOverlayEngine:
    """Perspective maps transparent garment PNGs to shoulder/hip body anchors."""
    def __init__(self, garments_dir):
        self.garments_dir = garments_dir
        self.cache = {}

    def _load(self, filename):
        if filename not in self.cache:
            path = os.path.join(self.garments_dir, filename)
            img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if img is None:
                return None
            if img.ndim == 3 and img.shape[2] == 3:
                img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
            self.cache[filename] = img
        return self.cache[filename]

    @staticmethod
    def destination_quad(landmarks, width_scale=1.20, collar_lift=0.08, hem_drop=0.05):
        ls = np.array(landmarks["left_shoulder"][:2], np.float32)
        rs = np.array(landmarks["right_shoulder"][:2], np.float32)
        if rs[0] < ls[0]:
            left, right, lh_key, rh_key = rs, ls, "right_hip", "left_hip"
        else:
            left, right, lh_key, rh_key = ls, rs, "left_hip", "right_hip"
        shoulder = right-left
        width = float(np.linalg.norm(shoulder))
        if width < 10:
            raise ValueError("Shoulders are too close together.")
        ux = shoulder / width
        uy = np.array([-ux[1], ux[0]], np.float32)
        if uy[1] < 0: uy = -uy
        lh, rh = landmarks.get(lh_key), landmarks.get(rh_key)
        if lh and rh and min(lh[2], rh[2]) >= 0.4:
            bl, br = np.array(lh[:2], np.float32), np.array(rh[:2], np.float32)
            torso_h = max(float(np.linalg.norm((bl+br)/2-(left+right)/2)), width*0.95)
        else:
            torso_h = width*1.38
            bl, br = left+uy*torso_h, right+uy*torso_h
        pad = width*(width_scale-1)*0.5
        top = uy*(torso_h*collar_lift)
        bottom = uy*(torso_h*hem_drop)
        return np.array([
            left-ux*pad-top, right+ux*pad-top,
            br+ux*(pad*.92)+bottom, bl-ux*(pad*.92)+bottom
        ], np.float32)

    def apply_garment(self, frame, landmarks, filename, scale_adjust=1.0):
        garment = self._load(filename)
        if garment is None:
            return frame
        gh, gw = garment.shape[:2]
        src = np.array([[0,0],[gw-1,0],[gw-1,gh-1],[0,gh-1]], np.float32)
        dst = self.destination_quad(
           landmarks,
           width_scale=1.20 * float(scale_adjust),
           collar_lift=0.08,
           hem_drop=0.05
        )
        warped = ImageProcessor.warp_garment_perspective(
            garment, src, dst, frame.shape
        )
        try:
            dst = self.destination_quad(
                landmarks,
                width_scale=1.20 * float(scale_adjust),
                collar_lift=0.08,
                hem_drop=0.05
            )
        except (ValueError, KeyError):
            return frame
        warped = ImageProcessor.warp_garment_perspective(garment, src, dst, frame.shape)
        return ImageProcessor.alpha_blend(frame, warped)
