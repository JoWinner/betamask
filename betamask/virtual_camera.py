"""DroidCam output protocol ported from DEV47APPS' GPL-2.0-or-later plugin.

Upstream: https://github.com/dev47apps/droidcam-obs-virtual-output
Copyright (C) 2021-2025 DEV47APPS. Python adaptation: BetaMask contributors.
Only the driver is required; OBS does not run. This bridge does not send audio.
"""
import ctypes
from ctypes import wintypes
import mmap
import os
import struct
import threading
import time

import cv2
import numpy as np

from .core import fit_frame, slate

CONTROL = 0x02020101
HEADER_SIZE = 1024
MAX_WIDTH, MAX_HEIGHT = 3860, 2160
MAP_SIZE = (HEADER_SIZE + MAX_WIDTH * MAX_HEIGHT * 3 + 31) & ~31


def parse_request(data):
    if len(data) < 28:
        return None
    version, control, checksum, width, height, interval, fmt = struct.unpack('<7i', data[:28])
    if control != CONTROL or checksum != (width ^ height ^ interval):
        return None
    if not (2 <= width <= MAX_WIDTH and 2 <= height <= MAX_HEIGHT and interval > 0):
        return None
    if width % 2 or height % 2:
        return None
    return width, height, interval


def to_yuy2(bgr):
    # OpenCV 4.12 performs the BT.601 limited-range conversion and chroma packing.
    return cv2.cvtColor(np.ascontiguousarray(bgr), cv2.COLOR_BGR2YUV_YUY2).tobytes()


class DroidCam:
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('The call camera requires Windows.')
        self.memory = None
        self.writer = self.reader = self.owner = None
        self.api = ctypes.WinDLL('kernel32', use_last_error=True)
        self.api.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        self.api.CreateEventW.restype = wintypes.HANDLE
        self.api.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        self.api.CreateMutexW.restype = wintypes.HANDLE
        self.api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.api.WaitForSingleObject.restype = wintypes.DWORD
        for name in ('SetEvent', 'ResetEvent', 'CloseHandle', 'ReleaseMutex'):
            getattr(self.api, name).argtypes = [wintypes.HANDLE]
            getattr(self.api, name).restype = wintypes.BOOL
        try:
            self.owner = self.api.CreateMutexW(None, False, 'Local\\BetaMaskCameraWriter')
            if not self.owner:
                raise ctypes.WinError(ctypes.get_last_error())
            if self.api.WaitForSingleObject(self.owner, 0) not in (0, 0x80):
                self.api.CloseHandle(self.owner)
                self.owner = None
                raise RuntimeError('Another BetaMask window is already sending video. Stop it first.')
            self.memory = mmap.mmap(-1, MAP_SIZE, tagname='DroidCamOBS_VideoOut1', access=mmap.ACCESS_WRITE)
            self.writer = self.api.CreateEventW(None, True, True, 'DroidCamOBS_VideoWr1')
            self.reader = self.api.CreateEventW(None, True, True, 'DroidCamOBS_VideoRd1')
            if not self.writer or not self.reader:
                raise ctypes.WinError(ctypes.get_last_error())
        except Exception:
            self.close()
            raise

    def request(self):
        return parse_request(self.memory[:28]) if self.memory else None

    def send(self, bgr):
        request = self.request()
        if not request:
            return False
        width, height, interval = request
        payload = to_yuy2(fit_frame(bgr, width, height))
        self.api.ResetEvent(self.writer)
        try:
            if self.api.WaitForSingleObject(self.reader, 5) != 0:
                return False
            # Negotiation may have changed while resizing; drop instead of writing wrong dimensions.
            if self.request() != request:
                return False
            self.memory[HEADER_SIZE:HEADER_SIZE + len(payload)] = payload
            return True
        finally:
            self.api.SetEvent(self.writer)

    def close(self):
        if self.memory is not None:
            self.memory.close()
            self.memory = None
        for name in ('writer', 'reader'):
            handle = getattr(self, name, None)
            if handle:
                self.api.CloseHandle(handle)
                setattr(self, name, None)
        if self.owner:
            self.api.ReleaseMutex(self.owner)
            self.api.CloseHandle(self.owner)
            self.owner = None


class CallOutput(threading.Thread):
    def __init__(self, frames, status):
        super().__init__(daemon=True)
        self.frames = frames
        self.status = status
        self.stop_event = threading.Event()

    def run(self):
        camera = None
        previous = None
        blank = slate()
        try:
            camera = DroidCam()
            while not self.stop_event.is_set():
                frame = self.frames.get(max_age=2.0)
                sent = camera.send(blank if frame is None else frame)
                message = 'Call camera active' if sent else 'Ready — select DroidCam Video in WhatsApp'
                if message != previous:
                    self.status(message)
                    previous = message
                self.stop_event.wait(1 / 15)
        except Exception as error:
            self.status('Call camera error: ' + str(error))
        finally:
            if camera:
                try:
                    for _ in range(3):
                        camera.send(blank)
                        time.sleep(0.03)
                finally:
                    camera.close()
            if self.stop_event.is_set():
                self.status('Call camera stopped')
