# BetaMask 0.1 — Windows test build

A small desktop app that swaps one face locally and sends the result directly
to a DroidCam virtual camera. **No OBS and no separate Python installation
are needed when using the packaged app.**

## Transfer and install

Copy `BetaMask-0.1.0-Setup.exe` to the other PC and run it. It installs for the
current user and provides an uninstaller. Alternatively extract the entire
portable ZIP and run `BetaMask.exe`; keep its `_internal` folder beside it.
The app is unsigned, so Windows may identify it as an unknown publisher.

One-time setup inside the app:

1. **Prepare models** downloads approximately 447 MiB. Read the separate
   non-commercial research model terms in the dialog. A failed download can
   be retried; completed verified models are reused.
2. **Install camera driver** opens the official signed DroidCam installer.
   Allow its Windows administrator prompt and restart if requested.

Do not install the OBS plugin; BetaMask talks to the driver directly. Do not
run OBS DroidCam output or another DroidCam sender alongside BetaMask.

## Three everyday actions

1. **Choose face:** use a clear, front-facing photo containing one person.
2. **Start preview:** verify the camera and result. The UI shows measured
   inference FPS; it is not a guaranteed output frame rate.
3. **Enable call camera:** in WhatsApp Desktop choose **DroidCam Video**.
   Keep the normal microphone selected. Keep BetaMask open during the call.

WhatsApp's own camera picker is still a manual action. BetaMask does not
modify WhatsApp or place calls. This build changes video, not voice.

## Hardware target

- Windows 10/11 x64; 8 GB RAM or more; approximately 2 GB free disk space.
- DirectX 12-capable Intel, AMD or NVIDIA graphics with current drivers.
- A physical webcam and camera access enabled in Windows Settings.
- Internet for first-time model and driver setup. Live processing is local.

Default: Light mode, 640×360, up to 15 processed frames per second, 320×320
face detection, one face, no enhancement. Faster hardware can use a larger
preview. A larger preview does not increase the swap model's 128-pixel face
detail. Integrated graphics share system RAM; close heavy apps on 8 GB PCs.
CPU mode is provided for compatibility and may be too slow for a useful call.
Hardware-specific speed and WhatsApp compatibility are not certified.

## Troubleshooting on the target PC

- **Camera missing in WhatsApp:** complete driver installation, fully quit
  and reopen WhatsApp, select DroidCam Video; reboot if needed.
- **Black camera / no frames:** stop other DroidCam/OBS senders, enable call
  camera in BetaMask, and leave its preview running.
- **Wrong webcam:** stop preview, choose another Camera number, start again.
- **GPU errors:** use CPU compatibility to isolate driver problems. Update
  the graphics driver before retrying automatic graphics.
- **Slow video:** use Light mode, close background apps, keep one face in
  view with even lighting. No enhancement is enabled.
- **No face detected:** output switches to a neutral slate. If processing
  stalls for two seconds, output also switches to a slate.
- **Download failure:** retry Prepare models. Hash-verified completed files
  are kept; partial files are never installed.
- **Startup failure:** see `%LOCALAPPDATA%\BetaMask\startup-error.txt`.
- **Report results:** use Save diagnostics. It includes device/runtime
  information, not your selected photo or camera footage.

Model files live in `%LOCALAPPDATA%\BetaMask\models`. The uninstaller removes
the app, but keeps these downloaded files and the separately installed driver.
Delete that model folder to reclaim space; uninstall the driver through
Windows separately. Source photos are never copied or persisted by the app.

## Build from source

Use Windows x64 and Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe tools\build.py
```

The build produces a portable ZIP and corresponding source ZIP. To generate
the EXE installer, install Inno Setup 7 and run its ISCC compiler against
`packaging\betamask.iss` after the Python build. No model files or personal
images are bundled.

This is a test release. See `docs/validation.md` for what was actually checked
and what still needs to be checked on the target computer.
