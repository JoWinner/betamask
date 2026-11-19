import hashlib
import struct
import threading
from pathlib import Path

import numpy as np
import pytest

from betamask.core import LatestFrame, fit_frame
from betamask.downloads import download_verified, valid_file
from betamask.virtual_camera import parse_request, to_yuy2


def test_latest_frame_drops_backlog_and_expires():
    box = LatestFrame()
    box.put('old', now=1)
    box.put('new', now=2)
    assert box.get(now=2.1, max_age=1) == 'new'
    assert box.get(now=4, max_age=1) is None
    box.clear()
    assert box.get(now=2.1) is None


def test_fit_frame_preserves_aspect_without_stretching():
    source = np.full((100, 100, 3), 255, np.uint8)
    out = fit_frame(source, 200, 100)
    assert out.shape == (100, 200, 3)
    assert out[:, :50].max() == 0
    assert out[:, 50:150].min() == 255


def test_hash_check_rejects_same_size_corruption(tmp_path):
    p = tmp_path / 'model'
    p.write_bytes(b'wrong')
    assert not valid_file(p, hashlib.sha256(b'right').hexdigest())


def test_download_bad_hash_keeps_existing_model(tmp_path):
    source = tmp_path / 'source'
    source.write_bytes(b'corrupt')
    dest = tmp_path / 'dest'
    dest.write_bytes(b'original')
    with pytest.raises(ValueError, match='checksum'):
        download_verified(source.as_uri(), dest, '0' * 64)
    assert dest.read_bytes() == b'original'
    assert not Path(str(dest) + '.part').exists()


def test_download_cancel_never_installs_partial_file(tmp_path):
    source = tmp_path / 'source'
    source.write_bytes(b'file')
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(InterruptedError):
        download_verified(source.as_uri(), tmp_path / 'dest', hashlib.sha256(b'file').hexdigest(), cancel=cancel)
    assert not (tmp_path / 'dest').exists()


def test_download_success(tmp_path):
    source = tmp_path / 'source'
    source.write_bytes(b'complete')
    dest = tmp_path / 'dest'
    download_verified(source.as_uri(), dest, hashlib.sha256(b'complete').hexdigest())
    assert dest.read_bytes() == b'complete'


def header(w=640, h=480, interval=666666, control=0x02020101, checksum=None):
    return struct.pack('<7i', 1, control, w ^ h ^ interval if checksum is None else checksum, w, h, interval, 0)


def test_driver_request_requires_valid_header_and_dimensions():
    assert parse_request(header()) == (640, 480, 666666)
    for blob in [b'', header(checksum=1), header(w=-1), header(w=99998), header(w=641), header(interval=0), header(control=0)]:
        assert parse_request(blob) is None


def test_yuy2_matches_black_and_white_video_levels():
    black = np.zeros((2, 2, 3), np.uint8)
    white = np.full((2, 2, 3), 255, np.uint8)
    assert to_yuy2(black) == bytes([16, 128, 16, 128] * 2)
    assert to_yuy2(white) == bytes([235, 128, 235, 128] * 2)
