# BetaMask test-release validation

## Target-machine acceptance

The supplied screenshot establishes Windows 11 x64, 8 GB RAM and an Intel
i5-1035G7. It does not establish the exact graphics adapter or driver.

After copying the installer to that computer:

1. Install BetaMask, prepare models, install the camera driver and restart
   if the driver installer asks.
2. Choose a face and start preview in Light mode. Record the reported
   provider and processing FPS. Try CPU compatibility if automatic graphics
   fails; CPU support is a fallback, not a speed guarantee.
3. Enable call camera, select DroidCam Video in WhatsApp and make a short
   test call. Confirm the recipient receives the transformed video and the
   normal microphone. Confirm Stop preview changes the call to the slate.

If something fails, save diagnostics from the app and record the visible
error. Do not send private face photos or call recordings as diagnostics.

## Development-machine checks — 2026-10-16

- Native Windows UI launch and rendered window: passed.
- Model files: all three pinned SHA-256 checks passed.
- Real CPU inference on a public astronaut image: face detected, 640×360
  output produced. Model loading took 21.53 seconds; one processed frame took
  3.00 seconds. Process resident memory after inference was approximately
  585 MiB. This is not peak memory, a GPU benchmark, or a target-PC speed claim.
- Existing focused checks: 8 passed in 1.12 seconds. They cover atomic
  downloads, stale frames, letterboxing and the camera protocol bounds/color
  layout. No broad test expansion was performed.
- Installed dependency consistency: passed (`pip check`).
- Independent source review: no release-blocking finding.

The CPU result is too slow for a smooth call on this development machine.
DirectML performance must be measured on the target GPU. The GPU is optional
for starting the engine, but important for useful live speed.

No physical webcam, virtual-camera driver installation or WhatsApp call was
performed on the development machine. The camera bridge was reviewed against
DEV47APPS' published protocol, but still needs end-to-end testing with the
real driver on the target computer. See the delivery report for frozen-app
and installer build results.
