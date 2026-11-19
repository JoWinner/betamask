import json
import os
from pathlib import Path
import queue
import threading
import webbrowser

import cv2
from PySide6.QtCore import Qt, QTimer, QLockFile
from PySide6.QtGui import QImage, QPixmap, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QComboBox,
    QVBoxLayout, QHBoxLayout, QFrame, QFileDialog, QMessageBox, QSizePolicy,
)

from .core import LatestFrame, slate
from .engine import LiveWorker
from .models import install_models, models_present, data_dir
from .setup import prepare_driver, diagnostics
from .virtual_camera import CallOutput

STYLE = '''
QWidget { background: #111b22; color: #edf3f5; font-family: 'Segoe UI'; font-size: 13px; }
QFrame#card { background: #19262f; border: 1px solid #30404b; border-radius: 12px; }
QLabel { background: transparent; }
QLabel#muted { color: #a6b9c5; }
QLabel#brand { font-size: 27px; font-weight: 700; }
QLabel#heading { font-size: 17px; font-weight: 600; }
QLabel#preview { background: #0a1116; color: #95adb9; border: 1px solid #30404b; border-radius: 12px; }
QPushButton { background: #243743; border: 1px solid #3b5361; padding: 11px 16px; border-radius: 7px; font-weight: 600; }
QPushButton:hover { background: #314a59; }
QPushButton:disabled { color: #637984; background: #1b2a33; border-color: #293b46; }
QPushButton#primary { background: #b6ef7c; color: #14220e; border: none; }
QPushButton#primary:hover { background: #c8ff90; }
QPushButton#primary:disabled { background: #31452c; color: #829477; }
QPushButton#stop { color: #ffb9af; }
QComboBox { background: #19262f; border: 1px solid #3b5361; border-radius: 5px; padding: 7px; min-width: 100px; }
QComboBox QAbstractItemView { background: #19262f; selection-background-color: #375368; }
'''


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('BetaMask · Live face camera')
        self.resize(1000, 760)
        self.setMinimumSize(780, 660)
        self.source = None
        self.worker = None
        self.call = None
        self.setup_thread = None
        self.setup_cancel = threading.Event()
        self.frames = LatestFrame()
        self.messages = queue.Queue(maxsize=100)
        self.closing = False
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(14)

        heading = QHBoxLayout()
        brand = QLabel('BetaMask')
        brand.setObjectName('brand')
        heading.addWidget(brand)
        heading.addStretch()
        tag = QLabel('LOCAL PROCESSING  /  WINDOWS TEST BUILD')
        tag.setObjectName('muted')
        heading.addWidget(tag)
        layout.addLayout(heading)
        subtitle = QLabel('Your face camera, in three steps.')
        subtitle.setObjectName('muted')
        layout.addWidget(subtitle)

        self.preview = QLabel('Your live preview will appear here\n\nChoose a face, then start your preview.')
        self.preview.setObjectName('preview')
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(480, 240)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.preview, 1)

        actions = QHBoxLayout()
        self.face_button = QPushButton('1   Choose face')
        self.preview_button = QPushButton('2   Start preview')
        self.preview_button.setObjectName('primary')
        self.call_button = QPushButton('3   Enable call camera')
        self.preview_button.setEnabled(False)
        self.call_button.setEnabled(False)
        for button in (self.face_button, self.preview_button, self.call_button):
            button.setMinimumHeight(48)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.face_button.clicked.connect(self.choose_face)
        self.preview_button.clicked.connect(self.toggle_preview)
        self.call_button.clicked.connect(self.toggle_call)

        options = QHBoxLayout()
        options.addWidget(QLabel('Camera'))
        self.camera = QComboBox()
        self.camera.addItems([f'Camera {i}' for i in range(6)])
        options.addWidget(self.camera)
        self.mode = QComboBox()
        self.mode.addItem('Graphics: automatic', 'auto')
        self.mode.addItem('CPU compatibility', 'cpu')
        options.addWidget(self.mode)
        self.quality = QComboBox()
        self.quality.addItem('Light · 360p / 8 GB', (640, 360))
        self.quality.addItem('Balanced · 480p', (640, 480))
        self.quality.addItem('Larger preview · 720p', (1280, 720))
        options.addWidget(self.quality)
        layout.addLayout(options)

        self.status = QLabel('One-time setup below. Processing speed depends on your graphics hardware.')
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(38)
        self.status.setObjectName('muted')
        layout.addWidget(self.status)
        self.call_status = QLabel('WhatsApp: choose DroidCam Video as the camera and keep your usual microphone.')
        self.call_status.setWordWrap(True)
        self.call_status.setObjectName('muted')
        layout.addWidget(self.call_status)

        setup = QFrame()
        setup.setObjectName('card')
        setup_layout = QVBoxLayout(setup)
        setup_layout.setContentsMargins(16, 12, 16, 12)
        setup_header = QLabel('Set up once. Then just open and go.')
        setup_header.setObjectName('heading')
        setup_layout.addWidget(setup_header)
        buttons = QHBoxLayout()
        self.models_button = QPushButton('Models ready' if models_present() else 'Prepare models · 447 MB')
        self.driver_button = QPushButton('Install camera driver')
        self.help_button = QPushButton('WhatsApp guide')
        self.diagnostics_button = QPushButton('Save diagnostics')
        for button in (self.models_button, self.driver_button, self.help_button, self.diagnostics_button):
            buttons.addWidget(button)
        setup_layout.addLayout(buttons)
        setup_note = QLabel('No photos are uploaded. Setup needs internet; live processing stays on this PC.')
        setup_note.setObjectName('muted')
        setup_note.setWordWrap(True)
        setup_layout.addWidget(setup_note)
        layout.addWidget(setup)
        self.models_button.clicked.connect(self.setup_models)
        self.driver_button.clicked.connect(self.setup_driver)
        self.help_button.clicked.connect(self.show_help)
        self.diagnostics_button.clicked.connect(self.save_diagnostics)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)

    def post(self, kind, text):
        try:
            self.messages.put_nowait((kind, text))
        except queue.Full:
            pass

    def choose_face(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Choose a clear photo with one face', '', 'Face photo (*.png *.jpg *.jpeg *.webp *.bmp)')
        if path:
            self.source = path
            self.face_button.setText('1   Face selected ✓')
            self.preview_button.setEnabled(True)
            self.status.setText('Face selected. Start preview to check the result before sending it to a call.')

    def set_busy(self, busy):
        for widget in (self.face_button, self.camera, self.mode, self.quality, self.models_button, self.driver_button):
            widget.setEnabled(not busy)

    def toggle_preview(self):
        if self.worker and self.worker.is_alive():
            self.worker.stop_event.set()
            self.frames.clear()
            self.preview_button.setEnabled(False)
            self.preview_button.setText('Stopping…')
            if self.call:
                self.call.stop_event.set()
            return
        if not models_present():
            self.status.setText('Click Prepare models below before starting the preview.')
            return
        if not self.source:
            return
        self.frames.clear()
        self.set_busy(True)
        self.preview_button.setText('Stop preview')
        self.worker = LiveWorker(self.source, self.camera.currentIndex(), self.mode.currentData(), self.quality.currentData(), self.frames, lambda s: self.post('preview', s))
        self.worker.start()

    def toggle_call(self):
        if self.call and self.call.is_alive():
            self.call.stop_event.set()
            self.call_button.setEnabled(False)
            self.call_status.setText('Stopping the call camera…')
            return
        self.call = CallOutput(self.frames, lambda s: self.post('call', s))
        self.call.start()
        self.call_button.setText('Stop call camera')

    def run_setup(self, work):
        if self.setup_thread and self.setup_thread.is_alive():
            return
        self.setup_cancel.clear()
        self.set_busy(True)
        self.preview_button.setEnabled(False)
        def task():
            try:
                work()
            except Exception as error:
                self.post('setup', 'Setup failed: ' + str(error))
            finally:
                self.post('setup_done', '')
        self.setup_thread = threading.Thread(target=task, daemon=True)
        self.setup_thread.start()

    def setup_models(self):
        answer = QMessageBox.question(self, 'Prepare face models',
            'Download about 447 MB of models from the Deep-Live-Cam model repository?\n\n'
            'These InsightFace models are published for non-commercial research use; the model terms are separate from this app’s GPL source license. Use a face you have permission to use.\n\n'
            'The files are verified against pinned SHA-256 checksums. No photo is uploaded.',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.run_setup(lambda: install_models(lambda s: self.post('setup', s), self.setup_cancel))

    def setup_driver(self):
        answer = QMessageBox.question(self, 'Install the call camera',
            'Open the official signed DroidCam driver installer?\n\n'
            'Windows may ask for administrator permission and a restart. This is needed once on the machine where you make calls. Close OBS or other DroidCam senders before using BetaMask.',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if answer == QMessageBox.Yes:
            self.run_setup(lambda: prepare_driver(lambda s: self.post('setup', s), self.setup_cancel))

    def show_help(self):
        QMessageBox.information(self, 'Use BetaMask with WhatsApp',
            'FIRST TIME\nPrepare models and install the camera driver below. Restart if requested.\n\n'
            'EVERY CALL\n1. Choose a clear photo containing one face.\n2. Start preview and check the result.\n3. Enable call camera. In WhatsApp Desktop, select DroidCam Video as the camera.\n\n'
            'Use your normal microphone. BetaMask changes video only. Keep this window open during the call.\n\n'
            'If the camera is missing, fully quit and reopen WhatsApp after driver setup. Close OBS/DroidCam output apps. If performance is slow, use Light mode and close other apps. Try CPU compatibility if the graphics driver fails.\n\n'
            'This test build has not been validated in a real WhatsApp call on your computer.')

    def save_diagnostics(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save diagnostics', 'BetaMask-diagnostics.json', 'JSON (*.json)')
        if not path:
            return
        self.diagnostics_button.setEnabled(False)
        def task():
            try:
                Path(path).write_text(json.dumps(diagnostics(), indent=2), encoding='utf-8')
                self.post('diagnostics', 'Diagnostics saved. No source photo or video is included.')
            except Exception as error:
                self.post('diagnostics', 'Could not save diagnostics: ' + str(error))
        threading.Thread(target=task, daemon=True).start()

    def display(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, _ = rgb.shape
        image = QImage(rgb.data, w, h, rgb.strides[0], QImage.Format_RGB888).copy()
        self.preview.setPixmap(QPixmap.fromImage(image).scaled(self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def poll(self):
        while not self.messages.empty():
            kind, text = self.messages.get_nowait()
            if kind == 'setup_done':
                self.set_busy(False)
                self.preview_button.setEnabled(self.source is not None)
                if models_present():
                    self.models_button.setText('Verify / repair models')
            elif kind == 'call':
                self.call_status.setText(text)
            else:
                self.status.setText(text)
                if kind == 'diagnostics':
                    self.diagnostics_button.setEnabled(True)
        if self.worker:
            frame = self.frames.get()
            if frame is not None:
                self.display(frame)
            elif self.worker.ready:
                self.display(slate(text='BetaMask | waiting for video'))
            if not self.worker.is_alive():
                self.frames.clear()
                self.display(slate())
                if self.call:
                    self.call.stop_event.set()
                self.set_busy(False)
                self.preview_button.setEnabled(True)
                self.preview_button.setText('2   Start preview')
                self.call_button.setEnabled(False)
                self.worker = None
            else:
                self.call_button.setEnabled(self.worker.ready and not self.worker.stop_event.is_set())
        if self.call and not self.call.is_alive():
            self.call = None
            self.call_button.setText('3   Enable call camera')
        if self.closing and not (self.worker or self.call or (self.setup_thread and self.setup_thread.is_alive())):
            self.close()

    def closeEvent(self, event):
        self.setup_cancel.set()
        # Setup threads only write .part files until verification. They need not
        # hold a closing window open during a network timeout.
        busy = self.worker or self.call
        if busy:
            self.closing = True
            self.frames.clear()
            if self.worker:
                self.worker.stop_event.set()
            if self.call:
                self.call.stop_event.set()
            self.status.setText('Stopping camera and releasing models…')
            self.setEnabled(False)
            event.ignore()
        else:
            event.accept()


def run(smoke_path=None):
    app = QApplication.instance() or QApplication([])
    lock = QLockFile(str(data_dir() / 'app.lock'))
    if not lock.tryLock(100):
        QMessageBox.information(None, 'BetaMask', 'BetaMask is already open. Use its existing window.')
        return 0
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    if smoke_path:
        def finish():
            window.grab().save(str(smoke_path))
            app.quit()
        QTimer.singleShot(700, finish)
    return app.exec()
