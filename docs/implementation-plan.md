# BetaMask implementation plan

Goal: deliver a Windows x64 test installer and portable app for the agreed three-action workflow.
Spec: [design.md](design.md). Implement inline in the current workspace, as requested by the user.

## Constraints

- Windows 10/11 x64; 8 GB RAM target; DirectML and CPU.
- No OBS or CUDA dependency. External driver installation is a one-time target-machine step.
- Downloaded AI models carry separate upstream research-use terms; no weights bundled.
- No performance or WhatsApp success claim without target-machine evidence.

## Tasks

1. Model setup and state: write tests for invalid hashes, partial downloads and stale frames; implement atomic verified downloads, metadata and a latest-frame mailbox.
2. Video engine: adapt the pinned MIT wrappers, use single-face inference, release recognition weights before swap loading, select DirectML with CPU retry; validate against real ONNX models.
3. Camera bridge: test protocol checksums, size limits, frame color layout and exclusive ownership; implement Windows shared memory/events with bounded waits and blank-on-stop.
4. Desktop app: build three-action UI, asynchronous setup and camera workers, model/driver setup and diagnostics; headless GUI smoke test, inspect screenshot.
5. Packaging: freeze Python/runtime, build per-user installer and portable ZIP, include source/license archive, test frozen launch and document remaining target-machine checks.

## Review focus

Interrupted downloads never replace a valid file. Webcam stalls must not transmit an old face indefinitely. No driver request may write beyond mapped memory. Stopping cannot block the UI or leave a raw camera frame in the virtual camera. Packaged resource paths must work independently of the development checkout.
