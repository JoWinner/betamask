"""Reproducible local freezing and delivery archives (no model redistribution)."""
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm',
        '--name', 'BetaMask', '--windowed', '--onedir',
        '--collect-binaries', 'onnxruntime',
        '--hidden-import', 'scipy.special._special_ufuncs',
        '--exclude-module', 'tkinter', '--exclude-module', 'matplotlib',
        '--exclude-module', 'IPython', '--exclude-module', 'pytest',
        'main.py'], cwd=ROOT, check=True)
    target = ROOT / 'dist/BetaMask'
    for name in ('README.md', 'LICENSE', 'THIRD_PARTY.md'):
        shutil.copy2(ROOT / name, target / name)
    shutil.copytree(ROOT / 'licenses', target / 'licenses', dirs_exist_ok=True)
    deps = target / 'licenses/dependencies'
    deps.mkdir(parents=True, exist_ok=True)
    inventory = []
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get('Name', 'unknown')
        inventory.append(f'{name}=={distribution.version}')
        for file in distribution.files or []:
            if any(word in str(file).lower() for word in ('license', 'copying', 'notice')):
                source = Path(distribution.locate_file(file))
                if source.is_file():
                    destination = deps / name / str(file).replace('..', '_')
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
    lock = '\n'.join(sorted(inventory)) + '\n'
    (ROOT / 'requirements-lock.txt').write_text(lock, encoding='utf-8')
    (target / 'requirements-lock.txt').write_text(lock, encoding='utf-8')
    artifacts = ROOT / 'artifacts'
    artifacts.mkdir(exist_ok=True)
    shutil.make_archive(str(artifacts / 'BetaMask-0.1.0-Portable'), 'zip', ROOT / 'dist', 'BetaMask')
    with zipfile.ZipFile(artifacts / 'BetaMask-0.1.0-Source.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for folder in ('betamask', 'vendor', 'tools', 'packaging', 'tests', 'docs', 'licenses'):
            for path in (ROOT / folder).rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts:
                    archive.write(path, 'BetaMask-source/' + path.relative_to(ROOT).as_posix())
        for name in ('main.py', 'README.md', 'LICENSE', 'THIRD_PARTY.md', 'requirements.txt', 'requirements-dev.txt', 'requirements-lock.txt'):
            archive.write(ROOT / name, 'BetaMask-source/' + name)
    print('Built portable and corresponding source archives.')


if __name__ == '__main__':
    main()
