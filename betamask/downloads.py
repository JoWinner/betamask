"""Atomic downloads. A partial or unverified file is never a usable model."""
import hashlib
import os
import urllib.request
from pathlib import Path


def valid_file(path, sha256):
    path = Path(path)
    if not path.is_file():
        return False
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest() == sha256


def download_verified(url, destination, sha256, progress=None, cancel=None):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(str(destination) + '.part')
    digest = hashlib.sha256()
    received = 0
    try:
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Download cancelled')
        request = urllib.request.Request(url, headers={'User-Agent': 'BetaMask/0.1'})
        with urllib.request.urlopen(request, timeout=120) as response, temporary.open('wb') as output:
            total = int(response.headers.get('Content-Length', 0))
            while True:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError('Download cancelled')
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                digest.update(chunk)
                received += len(chunk)
                if progress:
                    progress(received, total)
            output.flush()
            os.fsync(output.fileno())
        if digest.hexdigest() != sha256:
            raise ValueError('Download checksum did not match. Please retry setup.')
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
