# BetaMask 0.1.0 — Windows x64 test release

Built on 2026-10-16. Transfer **BetaMask-0.1.0-Setup.exe** to the target PC.
The portable ZIP is an alternative; extract its entire folder before running.
The source ZIP contains the application source, build scripts and notices.
SHA256SUMS.txt lets you verify the files after transfer.

## First use

Open BetaMask. Use Prepare models (approximately 447 MiB) and Install camera
driver once. The official driver installer may need administrator permission
and a restart. No OBS or Python installation is required.

Then: Choose face → Start preview → Enable call camera. In WhatsApp Desktop
select **DroidCam Video** and keep your ordinary microphone selected.

Use **Light · 360p / 8 GB** initially. Automatic graphics uses DirectML where
available; CPU compatibility is also provided. The supplied Surface's exact
GPU and its DirectML performance have not been verified.

## Checks completed

- Source app launched and its native Windows interface was visually inspected.
- Real CPU model inference produced a 640×360 face frame. One frame took
  approximately three seconds on the development machine, so CPU mode there
  is too slow for a smooth call. Engine process memory after inference was
  approximately 585 MiB, not a peak-memory measurement.
- Eight small existing checks passed; installed dependencies were consistent.
- The frozen EXE launched from a directory outside the development checkout,
  rendered its window and exited successfully.
- Portable and source archives built successfully. Inno Setup compiled the
  installer successfully with exit code 0.

## Still to verify on the target PC

Actual webcam input, DirectML speed, driver installation, and a real WhatsApp
call. The signed DroidCam driver was not installed on the development PC.
BetaMask's installer itself is unsigned. Model weights have separate
non-commercial research terms, shown before download.

If something fails, use Save diagnostics in the app and provide the visible
error. Diagnostics contain no selected face photo or camera video.
