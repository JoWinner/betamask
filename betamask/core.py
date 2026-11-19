"""Small, bounded pieces shared by capture, processing and output."""
import threading
import time

import cv2
import numpy as np


class LatestFrame:
    def __init__(self):
        self._lock = threading.Lock()
        self._value = None
        self._time = 0

    def put(self, value, now=None):
        with self._lock:
            self._value = value
            self._time = time.monotonic() if now is None else now

    def get(self, now=None, max_age=2.0):
        now = time.monotonic() if now is None else now
        with self._lock:
            return self._value if now - self._time <= max_age else None

    def clear(self):
        with self._lock:
            self._value = None
            self._time = 0


def fit_frame(frame, width, height):
    h, w = frame.shape[:2]
    scale = min(width / w, height / h)
    rw, rh = max(1, round(w * scale)), max(1, round(h * scale))
    resized = cv2.resize(frame, (rw, rh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    output = np.zeros((height, width, 3), dtype=np.uint8)
    x, y = (width - rw) // 2, (height - rh) // 2
    output[y:y + rh, x:x + rw] = resized
    return output


def slate(width=640, height=360, text='BetaMask | camera paused'):
    result = np.full((height, width, 3), (30, 24, 19), dtype=np.uint8)
    cv2.putText(result, text, (24, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (185, 205, 205), 1, cv2.LINE_AA)
    return result
