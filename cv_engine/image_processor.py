#image_processor.py

import base64
import binascii
import cv2
import numpy as np

class ImageProcessor:
    @staticmethod
    def decode_base64_image(data_url):
        if not data_url or not isinstance(data_url, str):
            return None
        try:
            encoded = data_url.split(",", 1)[-1]
            raw = base64.b64decode(encoded, validate=True)
            arr = np.frombuffer(raw, dtype=np.uint8)
            return cv2.imdecode(arr, cv2.IMREAD_COLOR)
        except (ValueError, binascii.Error):
            return None

    @staticmethod
    def encode_base64_jpeg(frame, quality=82):
        ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
        if not ok:
            raise RuntimeError("Could not encode processed frame.")
        return "data:image/jpeg;base64," + base64.b64encode(buffer).decode("ascii")

    @staticmethod
    def warp_garment_perspective(garment, src_pts, dst_pts, output_shape):
        h, w = output_shape[:2]
        matrix = cv2.getPerspectiveTransform(src_pts.astype(np.float32), dst_pts.astype(np.float32))
        return cv2.warpPerspective(
            garment, matrix, (w, h), flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)
        )

    @staticmethod
    def alpha_blend(base, overlay):
        alpha = overlay[:, :, 3:4].astype(np.float32) / 255.0
        if not np.any(alpha):
            return base
        blended = alpha * overlay[:, :, :3].astype(np.float32) + (1-alpha) * base.astype(np.float32)
        return np.clip(blended, 0, 255).astype(np.uint8)
