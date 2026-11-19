import os
import sys

# Set before OpenCV import; guard accidental huge image allocation.
os.environ.setdefault('OPENCV_IO_MAX_IMAGE_PIXELS', str(40_000_000))

if __name__ == '__main__':
    from betamask.ui import run
    smoke = None
    if '--smoke' in sys.argv:
        smoke = sys.argv[sys.argv.index('--smoke') + 1]
    try:
        raise SystemExit(run(smoke))
    except Exception:
        import traceback
        from pathlib import Path
        from betamask.models import data_dir
        path = data_dir() / 'startup-error.txt'
        path.write_text(traceback.format_exc(), encoding='utf-8')
        if os.name == 'nt':
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f'BetaMask could not start. Details saved to:\n{path}', 'BetaMask', 0x10)
        raise
