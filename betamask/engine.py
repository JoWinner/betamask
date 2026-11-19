"""One-source, one-face pipeline with bounded memory and explicit providers."""
import gc
import threading
import time
from types import SimpleNamespace

import cv2
import numpy as np
import onnxruntime as ort

from vendor.insightface.model_zoo.scrfd import SCRFD
from vendor.insightface.model_zoo.arcface_onnx import ArcFaceONNX
from vendor.insightface.model_zoo.inswapper import INSwapper
from .core import LatestFrame, fit_frame, slate
from .models import model_dir, verify_models


def session(path, mode='auto'):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.enable_mem_pattern = False
    options.enable_cpu_mem_arena = False
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    options.log_severity_level = 3
    providers = ['CPUExecutionProvider']
    if mode != 'cpu' and 'DmlExecutionProvider' in ort.get_available_providers():
        providers.insert(0, 'DmlExecutionProvider')
    try:
        return ort.InferenceSession(str(path), sess_options=options, providers=providers)
    except Exception:
        if providers == ['CPUExecutionProvider']:
            raise
        return ort.InferenceSession(str(path), sess_options=options, providers=['CPUExecutionProvider'])


class SwapEngine:
    def __init__(self, source_path, mode='auto', status=lambda text: None):
        self.detector = self.swapper = self.source = None
        verify_models(status)
        cv2.setNumThreads(2)
        models = model_dir()
        status('Loading face detector…')
        detector_session = session(models / 'det_10g.onnx', mode)
        self.detector = SCRFD(str(models / 'det_10g.onnx'), session=detector_session)
        self.detector.prepare(0, input_size=(320, 320), det_thresh=0.5)
        source = cv2.imdecode(np.fromfile(source_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if source is None:
            raise ValueError('Cannot read that photo. Choose a JPG or PNG image.')
        # Bound large phone photos before detection and alignment.
        if max(source.shape[:2]) > 1600:
            scale = 1600 / max(source.shape[:2])
            source = cv2.resize(source, None, fx=scale, fy=scale)
        boxes, landmarks = self.detector.detect(source, input_size=(640, 640))
        if len(boxes) != 1:
            raise ValueError('Choose a clear photo with exactly one visible face.')
        status('Reading your selected face…')
        # Recognition is needed only once. Release it before loading the swap model.
        recognition = ArcFaceONNX(str(models / 'w600k_r50.onnx'), session=session(models / 'w600k_r50.onnx', 'cpu'))
        face = SimpleNamespace(kps=landmarks[0])
        embedding = recognition.get(source, face)
        norm = np.linalg.norm(embedding)
        if not np.isfinite(norm) or norm < 1e-8:
            raise ValueError('Could not read this face. Try a sharper, front-facing photo.')
        self.source = SimpleNamespace(normed_embedding=embedding / norm)
        del recognition, source, face, embedding
        gc.collect()
        status('Loading live face swap…')
        self.swapper = INSwapper(str(models / 'inswapper_128_fp16.onnx'), session=session(models / 'inswapper_128_fp16.onnx', mode))
        active = self.swapper.session.get_providers()
        self.provider = 'DirectML GPU' if 'DmlExecutionProvider' in active else 'CPU'
        # Warm up the actual graph now. Provider enumeration alone is not evidence it runs.
        latent = np.dot(self.source.normed_embedding.reshape(1, -1), self.swapper.emap)
        latent = (latent / np.linalg.norm(latent)).astype(np.float32)
        inputs = self.swapper.session.get_inputs()
        blob = np.zeros((1, 3, 128, 128), dtype=np.float32)
        try:
            self.swapper.session.run(None, {inputs[0].name: blob, inputs[1].name: latent})
        except Exception:
            if self.provider == 'CPU':
                raise
            status('GPU could not run this model; switching to CPU…')
            self.swapper.session = session(models / 'inswapper_128_fp16.onnx', 'cpu')
            self.detector.session = session(models / 'det_10g.onnx', 'cpu')
            self.provider = 'CPU (GPU fallback)'
            self.swapper.session.run(None, {inputs[0].name: blob, inputs[1].name: latent})

    def process(self, frame):
        boxes, landmarks = self.detector.detect(frame, max_num=1)
        if len(boxes) == 0:
            return slate(frame.shape[1], frame.shape[0], 'BetaMask | move into view'), False
        target = SimpleNamespace(kps=landmarks[0])
        result = self.swapper.get(frame, target, self.source, paste_back=True)
        return result, True


class Capture(threading.Thread):
    def __init__(self, index, size, frames, stop_event):
        super().__init__(daemon=True)
        self.index, self.size, self.frames, self.stop_event = index, size, frames, stop_event
        self.error = None

    def run(self):
        cap = None
        try:
            cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap.release()
                cap = cv2.VideoCapture(self.index, cv2.CAP_MSMF)
            if not cap.isOpened():
                raise RuntimeError('Cannot open webcam. Close other camera apps, check Windows camera permissions, or choose another camera number.')
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.size[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.size[1])
            cap.set(cv2.CAP_PROP_FPS, 15)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            sequence = 0
            while not self.stop_event.is_set():
                ok, frame = cap.read()
                if not ok:
                    raise RuntimeError('Webcam disconnected or stopped delivering video.')
                sequence += 1
                self.frames.put((sequence, fit_frame(frame, *self.size)))
        except Exception as error:
            self.error = str(error)
        finally:
            self.frames.clear()
            if cap:
                cap.release()


class LiveWorker(threading.Thread):
    def __init__(self, source, index, mode, size, output, status):
        super().__init__(daemon=True)
        self.source, self.index, self.mode, self.size = source, index, mode, size
        self.output, self.status = output, status
        self.stop_event = threading.Event()
        self.ready = False
        self.error = None
        self.fps = 0.0
        self.provider = ''

    def run(self):
        capture = None
        try:
            engine = SwapEngine(self.source, self.mode, self.status)
            if self.stop_event.is_set():
                return
            self.provider = engine.provider
            frames = LatestFrame()
            capture = Capture(self.index, self.size, frames, self.stop_event)
            capture.start()
            last_sequence = -1
            last_arrival = time.monotonic()
            while not self.stop_event.is_set():
                if capture.error:
                    raise RuntimeError(capture.error)
                item = frames.get(max_age=1.0)
                if item is None or item[0] == last_sequence:
                    if time.monotonic() - last_arrival > 5:
                        raise RuntimeError('Webcam is not delivering frames. Check camera access in Windows Settings.')
                    self.stop_event.wait(0.01)
                    continue
                last_sequence, frame = item
                last_arrival = time.monotonic()
                started = time.monotonic()
                swapped, found = engine.process(frame)
                elapsed = time.monotonic() - started
                self.fps = 1 / max(elapsed, 0.001)
                if self.stop_event.is_set():
                    break
                self.output.put(swapped)
                self.ready = True
                self.status(f'{self.provider} · {self.fps:.1f} processing FPS' + ('' if found else ' · no face detected'))
                self.stop_event.wait(max(0, 1 / 15 - elapsed))
        except Exception as error:
            self.error = str(error)
            self.status('Preview stopped: ' + str(error))
        finally:
            self.ready = False
            self.stop_event.set()
            self.output.clear()
            if capture:
                capture.join(timeout=1)
            gc.collect()
