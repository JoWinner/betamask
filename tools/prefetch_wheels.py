"""Optional build helper: fetch independent large wheels concurrently."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

PACKAGES = {
    'PySide6-Essentials': '6.8.3', 'shiboken6': '6.8.3',
    'onnxruntime-directml': '1.24.4', 'onnx': '1.19.1',
    'scipy': '1.17.1', 'scikit-image': '0.25.2',
    'pillow': '12.3.0', 'sympy': '1.14.0',
}


def fetch(item):
    name, version = item
    directory = Path(__file__).resolve().parents[1] / '.cache/wheels'
    directory.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{version}/json', timeout=120) as response:
        metadata = json.load(response)
    wheels = [x for x in metadata['urls'] if x['filename'].endswith('.whl') and (
        'py3-none-any' in x['filename'] or (
            'win_amd64' in x['filename'] and any(tag in x['filename'] for tag in ('cp312-', 'cp39-abi3', 'cp38-abi3', 'cp37-abi3'))))]
    if not wheels:
        print(name, 'no compatible wheel', flush=True)
        return
    wheel = wheels[0]
    dest = directory / wheel['filename']
    if dest.exists():
        return
    temp = dest.with_suffix('.part')
    digest = hashlib.sha256()
    with urllib.request.urlopen(wheel['url'], timeout=240) as response, temp.open('wb') as output:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            output.write(chunk)
    if digest.hexdigest() != wheel['digests']['sha256']:
        temp.unlink(missing_ok=True)
        raise ValueError('Wheel checksum mismatch: ' + name)
    temp.replace(dest)
    print('Downloaded and verified', dest.name, flush=True)


if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for result in pool.map(fetch, PACKAGES.items()):
            pass
