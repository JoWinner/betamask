"""One-shot local model/inference check; never opens a webcam or installs drivers."""
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cv2
import psutil
from betamask.engine import SwapEngine
from betamask.core import fit_frame

image = cv2.imread(str(ROOT / '.cache/astronaut.png'))
if image is None:
    raise SystemExit('Public astronaut fixture is missing from .cache/astronaut.png')
started = time.monotonic()
engine = SwapEngine(str(ROOT / '.cache/astronaut.png'), 'cpu', print)
loaded = time.monotonic()
frame, found = engine.process(fit_frame(image, 640, 360))
finished = time.monotonic()
if not found or frame.shape != (360, 640, 3):
    raise SystemExit('Real-model inference failed to produce the expected face frame')
cv2.imwrite(str(ROOT / 'artifacts/inference-check.jpg'), frame)
report = {
    'provider': engine.provider, 'face_detected': found,
    'load_seconds': round(loaded - started, 2),
    'single_frame_seconds': round(finished - loaded, 2),
    'process_rss_mb': round(psutil.Process().memory_info().rss / 1048576),
    'frame_shape': list(frame.shape),
    'note': 'CPU smoke test on development machine, not a target-machine FPS benchmark.',
}
(ROOT / 'artifacts/inference-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report))
