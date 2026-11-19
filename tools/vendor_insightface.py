"""Fetch just the MIT inference wrappers from a hash-pinned source release."""
import hashlib
import io
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://files.pythonhosted.org/packages/0b/8d/0f4af90999ca96cf8cb846eb5ae27c5ef5b390f9c090dd19e4fa76364c13/insightface-0.7.3.tar.gz'
SHA = 'f191f719612ebb37018f41936814500544cd0f86e6fcd676c023f354c668ddf7'
data = urllib.request.urlopen(URL, timeout=60).read()
assert hashlib.sha256(data).hexdigest() == SHA
with tarfile.open(fileobj=io.BytesIO(data)) as archive:
    for relative in ('model_zoo/scrfd.py', 'model_zoo/inswapper.py', 'model_zoo/arcface_onnx.py', 'utils/face_align.py'):
        target = ROOT / 'vendor/insightface' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.extractfile('insightface-0.7.3/insightface/' + relative).read())
    for folder in ('vendor', 'vendor/insightface', 'vendor/insightface/model_zoo', 'vendor/insightface/utils'):
        (ROOT / folder / '__init__.py').write_text('')
    for member in archive.getmembers():
        if member.name.endswith('/LICENSE'):
            (ROOT / 'licenses/InsightFace-MIT.txt').write_bytes(archive.extractfile(member).read())
            break
print('Vendored InsightFace 0.7.3 inference wrappers; source SHA256 verified.')
