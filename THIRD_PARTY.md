# Third-party components

BetaMask source is GPL-2.0-or-later. See LICENSE. Corresponding application
source, build scripts and the adapted camera bridge accompany each release.

## Camera bridge

`betamask/virtual_camera.py` is a Python adaptation of the shared-memory layout
and synchronization protocol published by DEV47APPS:
https://github.com/dev47apps/droidcam-obs-virtual-output
Copyright (C) 2021–2025 DEV47APPS. GPL-2.0-or-later.
No DroidCam driver binary or OBS binary is redistributed. The app downloads
the official signed driver on request, verifies its SHA-256 and Windows
signature, and opens the vendor's interactive installer. Driver terms remain
those of its publisher. BetaMask is not affiliated with DroidCam or WhatsApp.

## InsightFace

Four inference modules are vendored from insightface 0.7.3 (MIT): SCRFD,
ArcFaceONNX, INSwapper, and face_align. Namespace initializers are local.
The package tarball SHA-256 and reproducible extraction are in
`tools/vendor_insightface.py`. See `licenses/InsightFace-MIT.txt`.
https://github.com/deepinsight/insightface/tree/master/python-package

Pretrained InsightFace models are published for non-commercial research use.
This app's GPL license does not grant broader rights to model weights.
No weights are included in the installer. Downloads use the Deep-Live-Cam
mirror at a pinned revision with SHA-256 verification. See betamask/models.py.
https://github.com/deepinsight/insightface#license
https://huggingface.co/hacksider/deep-live-cam

## Bundled runtime

- Python — PSF license; https://www.python.org/psf/license/
- PySide6 / Qt — LGPL-3.0; https://doc.qt.io/qtforpython-6/licenses.html
- Shiboken6 — LGPL-3.0; https://code.qt.io/cgit/pyside/pyside-setup.git/
- ONNX Runtime DirectML — MIT; https://github.com/microsoft/onnxruntime
- ONNX — Apache-2.0; https://github.com/onnx/onnx
- OpenCV Python headless — MIT packaging / Apache-2.0 OpenCV; https://github.com/opencv/opencv-python
- NumPy, SciPy, scikit-image — BSD; see their bundled license notices.
- psutil — BSD-3-Clause; https://github.com/giampaolo/psutil
- PyInstaller — GPL with bootloader exception; https://pyinstaller.org/en/stable/license.html

The build collects installed dependency metadata and license files into
`licenses/dependencies`. The portable/installed distribution retains separate
DLLs so compatible Qt/PySide library replacements are possible. The source
archive includes the build procedure. Transitive dependencies retain their
respective licenses; full installed versions are recorded in requirements-lock.txt.
