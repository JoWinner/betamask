# BetaMask Windows test build

User request: a custom, installable Windows application that reduces live face swapping for WhatsApp to three actions and targets machines with at least 8 GB RAM. The supplied machine is a Windows 11 x64 Surface Laptop 3 with an i5-1035G7; its actual GPU is not shown.

## Product

Choose face → Start preview → Enable call camera. WhatsApp still needs the user to select DroidCam Video. One-time setup downloads verified models and installs the official signed virtual-camera driver on the target machine. No OBS, Python installation, CUDA toolkit, cloud processing, or face uploads are required for everyday use.

Native PySide6 interface with large preview, three numbered actions, compact camera and performance controls, model setup, driver setup, and diagnostics export. The default is 640×360 at a requested 15 FPS, detection at 320×320, one face, no enhancement. Actual inference FPS is displayed. CPU mode remains available; DirectML attempts acceleration across compatible Intel, AMD and NVIDIA adapters. Compatibility is a target, not a tested performance guarantee.

## Architecture

Python x64 application packaged with PyInstaller. The engine uses narrowly vendored MIT InsightFace model wrappers, ONNX Runtime DirectML, OpenCV, and downloaded model weights whose separate terms are shown before setup. Source recognition runs once and releases its session before the swap session loads. No face-enhancement model is loaded. Capture and processing use a latest-frame mailbox so the camera never builds a frame backlog. The UI polls the latest output, rather than enqueueing image signals.

The camera bridge implements the published DroidCam shared-memory protocol using Windows APIs and YUY2 frames. It is derived from the GPL-2.0-or-later OBS plugin, so BetaMask source is distributed under GPL-2.0-or-later. The driver is downloaded from its official release, hash checked and signature checked before launching its own installer. No driver is installed on the development computer during the build.

## Failure behavior

Missing face, source with multiple faces, invalid models, missing camera, busy driver, disconnected webcam and unsupported GPU yield actionable errors. No detected target face produces a neutral frame. Stop/error blanks output before releasing the bridge. A separate output timer replaces stale processed frames with a neutral slate. Source paths and images are not persisted. Diagnostic export includes runtime/provider/version information, not camera footage or face images.

## Verification and delivery

Test checksums, interrupted downloads, protocol header bounds, YUY2 layout, stale-frame behavior, source validation and single-instance output ownership. Perform headless UI startup, real model loading and inference with a public test image, CPU/provider fallback tests, memory measurement and a Windows build smoke test. Deliver an installer executable, portable ZIP, corresponding source ZIP and a clear target-machine checklist. A real webcam call and DirectML on the Surface remain target-machine acceptance tests.
