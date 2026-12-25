"""Build once and exercise the exact release archives outside the checkout."""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def release_notes(tag: str) -> str:
    version = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', tag) or tag != f'v{version}':
        raise ValueError(f'Tag {tag} does not match project version {version}')
    log = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
    notes = log.partition(f'\n## {version}\n')[2].partition('\n## ')[0].strip()
    if not notes:
        raise ValueError(f'Missing changelog entry for {version}')
    return f'{notes}\n\nInstall: `uvx luxsin-mcp@{version}`\n'


def check_archive(archive: Path) -> None:
    if archive.suffix == '.whl':
        with zipfile.ZipFile(archive) as wheel:
            names = [name for name in wheel.namelist() if not name.endswith('/')]
    else:
        with tarfile.open(archive) as sdist:
            names = [m.name.split('/', 1)[1] for m in sdist if m.isfile()]
    expected = {
        '__init__.py', 'device.py', 'server.py', '_common/__init__.py',
        '_common/crypto.py', '_common/device_rules.py', '_common/product_schemas.py',
    }
    for schema in ('Enums', 'SyncPeq', 'Luxsin-B9', 'Luxsin-BD9', 'Luxsin-BH9', 'Luxsin-X8', 'Luxsin-X9'):
        expected.add(f'_common/schemas/{schema}.json')
    packaged = set()
    for name in names:
        if name in ('pyproject.toml', 'pyproject.toml.orig', 'README.md', 'PKG-INFO'):
            continue
        if re.fullmatch(r'luxsin_mcp-[^/]+\.dist-info/(METADATA|WHEEL|RECORD|entry_points.txt)', name):
            continue
        prefix = 'luxsin_mcp/' if archive.suffix == '.whl' else 'src/luxsin_mcp/'
        if not name.startswith(prefix):
            raise ValueError(f'Unexpected packaged file: {name}')
        packaged.add(name.removeprefix(prefix))
    if packaged != expected:
        raise ValueError(f'Unexpected or missing files in {archive.name}: {sorted(packaged ^ expected)}')


def verify(output: Path, tag: str | None) -> None:
    notes = release_notes(tag) if tag else None
    if output.exists() and any(output.iterdir()):
        raise ValueError('Choose an empty output directory')
    output.mkdir(parents=True, exist_ok=True)
    packages = output / 'packages'
    subprocess.run(['uv', 'lock', '--check'], cwd=ROOT, check=True)
    subprocess.run(['uv', 'build', '--no-sources', '--no-create-gitignore', '--out-dir', packages], cwd=ROOT, check=True)
    archives = sorted(packages.iterdir())
    if len(archives) != 2 or {a.suffix for a in archives} != {'.gz', '.whl'}:
        raise ValueError('Expected exactly one wheel and one sdist')
    with tempfile.TemporaryDirectory() as tmp:
        constraints = Path(tmp) / 'constraints.txt'
        subprocess.run(['uv', 'export', '--locked', '--no-emit-project', '--no-hashes', '--quiet',
                        '--output-file', constraints], cwd=ROOT, check=True)
        for archive in archives:
            check_archive(archive)
            env = Path(tmp) / archive.name.replace('.', '-')
            subprocess.run(['uv', 'venv', '--python', sys.executable, env], cwd=tmp, check=True)
            python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
            subprocess.run(['uv', 'pip', 'install', '--python', python, '-c', constraints, archive], cwd=tmp, check=True)
            subprocess.run([python, '-I', '-c', '''
from importlib import metadata, util
from luxsin_mcp import server
assert util.find_spec('luxsin_common') is None
assert not any('luxsin-common' in r.lower().replace('_', '-') or 'file:' in r
               for r in metadata.requires('luxsin-mcp'))
assert server.load_schema('SyncPeq')['syncPeq']['properties']
'''], cwd=tmp, check=True)
            subprocess.run([python, '-I', '-B', '-m', 'unittest', 'discover', '-s', ROOT / 'tests', '-v'], cwd=tmp, check=True)
    sums = ''.join(f'{hashlib.sha256(a.read_bytes()).hexdigest()}  {a.name}\n' for a in archives)
    (output / 'SHA256SUMS').write_text(sums, encoding='utf-8')
    if notes:
        (output / 'notes.md').write_text(notes, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    verify(args.output.resolve(), args.tag)
