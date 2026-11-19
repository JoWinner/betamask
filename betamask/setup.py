"""Target-machine setup. Downloads are pinned; installation stays interactive."""
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

from .downloads import download_verified, valid_file
from .models import data_dir, models_present

DRIVER_URL = 'https://github.com/dev47apps/droidcam-obs-virtual-output/releases/download/0.2.2/DroidCam.Drivers.7.1.2.exe'
DRIVER_SHA = 'dcaaa12cce1843ab7421c0c389e260fcc94b20c9bc24d59978b73972819d8ca1'


def prepare_driver(status, cancel=None):
    path = data_dir() / 'downloads' / 'DroidCam.Drivers.7.1.2.exe'
    if not valid_file(path, DRIVER_SHA):
        status('Downloading the official camera driver…')
        download_verified(DRIVER_URL, path, DRIVER_SHA, cancel=cancel)
    # File path is supplied as a separate argument through an environment variable.
    env = dict(os.environ, BETAMASK_DRIVER=str(path))
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    verification = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
         "$s=Get-AuthenticodeSignature -LiteralPath $env:BETAMASK_DRIVER; if($s.Status -ne 'Valid'){exit 1}"],
        env=env, capture_output=True, creationflags=flags, timeout=45)
    if verification.returncode:
        raise RuntimeError('Windows could not validate the driver signature. Check your internet connection and Windows updates, then retry.')
    if cancel is not None and cancel.is_set():
        return
    status('Follow the camera driver installer. Restart Windows if it asks, then reopen BetaMask.')
    os.startfile(str(path))


def diagnostics():
    import psutil
    import onnxruntime
    from . import __version__
    report = {
        'app': 'BetaMask', 'version': __version__, 'os': platform.platform(),
        'architecture': platform.machine(), 'python': platform.python_version(),
        'ram_gb': round(psutil.virtual_memory().total / 1024**3, 1),
        'available_ram_gb': round(psutil.virtual_memory().available / 1024**3, 1),
        'runtime': onnxruntime.__version__, 'providers': onnxruntime.get_available_providers(),
        'models_present': models_present(), 'packaged': bool(getattr(sys, 'frozen', False)),
    }
    try:
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
            'Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion | ConvertTo-Json -Compress'],
            capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode == 0:
            report['graphics'] = json.loads(result.stdout)
    except Exception:
        report['graphics'] = 'Could not query adapter'
    return report
