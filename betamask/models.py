import os
from pathlib import Path

from .downloads import download_verified, valid_file

MODEL_REVISION = '581e70b61240b7928404c17900437f47cfe94133'
BASE = f'https://huggingface.co/hacksider/deep-live-cam/resolve/{MODEL_REVISION}/'
MODELS = {
    'det_10g.onnx': ('buffalo_l/buffalo_l/det_10g.onnx', '5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91'),
    'w600k_r50.onnx': ('buffalo_l/buffalo_l/w600k_r50.onnx', '4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43'),
    'inswapper_128_fp16.onnx': ('inswapper_128_fp16.onnx', '6d51a9278a1f650cffefc18ba53f38bf2769bf4bbff89267822cf72945f8a38b'),
}


def data_dir():
    path = Path(os.environ.get('BETAMASK_DATA_DIR', Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'BetaMask'))
    path.mkdir(parents=True, exist_ok=True)
    return path


def model_dir():
    path = data_dir() / 'models'
    path.mkdir(exist_ok=True)
    return path


def models_present():
    return all((model_dir() / name).is_file() for name in MODELS)


def verify_models(progress=lambda text: None):
    for name, (_, digest) in MODELS.items():
        progress('Checking ' + name)
        if not valid_file(model_dir() / name, digest):
            raise ValueError('Missing or damaged models. Run Prepare models first.')


def install_models(progress=lambda text: None, cancel=None):
    for name, (remote, digest) in MODELS.items():
        destination = model_dir() / name
        if valid_file(destination, digest):
            continue
        def report(done, total, label=name):
            progress(f'{label}: {done // 1048576} / {total // 1048576} MB')
        download_verified(BASE + remote, destination, digest, report, cancel)
    progress('Models ready. Choose a face to begin.')
