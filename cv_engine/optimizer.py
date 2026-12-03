import cv2

class FrameOptimizer:
    """Downscales frames and smooths landmarks with EMA + short dropout grace period."""
    def __init__(self, max_width=720, smoothing_alpha=0.30, max_missed_frames=5):
        self.max_width = max_width
        self.alpha = smoothing_alpha
        self.max_missed_frames = max_missed_frames
        self._smoothed = None
        self._missed = 0

    def resize_for_processing(self, frame):
        h, w = frame.shape[:2]
        if w <= self.max_width:
            return frame
        scale = self.max_width / float(w)
        return cv2.resize(frame, (self.max_width, int(h * scale)), interpolation=cv2.INTER_AREA)

    def stabilize_landmarks(self, current):
        if current is None:
            if self._smoothed is not None and self._missed < self.max_missed_frames:
                self._missed += 1
                return self._smoothed, True
            self.reset()
            return None, False
        self._missed = 0
        if self._smoothed is None:
            self._smoothed = current
            return current, False
        blended = {}
        for key, (x, y, vis) in current.items():
            if key in self._smoothed:
                px, py, _ = self._smoothed[key]
                blended[key] = (self.alpha*x + (1-self.alpha)*px,
                                self.alpha*y + (1-self.alpha)*py, vis)
            else:
                blended[key] = (x, y, vis)
        self._smoothed = blended
        return blended, False

    def reset(self):
        self._smoothed = None
        self._missed = 0
