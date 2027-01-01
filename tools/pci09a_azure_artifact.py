"""Build and exercise an unpublished Azure-only prototype using an offline wheelhouse."""
import argparse
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
import tempfile
import venv
from zipfile import ZipFile

from pci_exclusions import unread


ROOT = Path(__file__).resolve().parents[1]
NAME = 'piarun-azure-prototype'
PACKAGES = (
    'piarun/model', 'piarun/engine', 'piarun/contracts', 'piarun/providers/azure',
    'piarun/rules/azure', 'piarun/scan/azure', 'piarun/report/azure',
)
SHARED = ('piarun', 'piarun/providers', 'piarun/rules', 'piarun/scan', 'piarun/report')
NOTICES = ('LICENSE', 'NOTICE.md', 'CHANGES.md', 'licenses/Apache-2.0.txt')
FIXTURES = ('tests/__init__.py', 'tests/offline.py', 'tests/contract/__init__.py',
            'tests/contract/azure_bridge_harness.py', 'tests/contract/azure_report_cases.py')
DIRECT = ('aiohttp', 'asyncio-throttle', 'azure-core', 'azure-identity', 'yarl')


def run(arguments, cwd=ROOT):
    env = {**os.environ, 'PIP_CONFIG_FILE': os.devnull, 'PIP_NO_INDEX': '1', 'PYTHONUTF8': '1'}
    result = subprocess.run(arguments, cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        raise RuntimeError(result.stdout.decode('utf-8', errors='replace')[-3500:])
    return result.stdout


def snapshot(revision):
    """Archive only owned packages and shared Azure dependencies, using committed bytes."""
    names = run(['git', 'ls-tree', '-r', '--name-only', revision, '--', *SHARED]).decode().splitlines()
    sources = tuple(name for name in names if name.endswith('.py') and not unread(name) and (
        PurePosixPath(name).parent.as_posix() in SHARED or name.startswith(tuple(p + '/' for p in PACKAGES))))
    archive = run(['git', 'archive', '--format=zip', revision, '--', *sources, *NOTICES])
    with ZipFile(BytesIO(archive)) as files:
        return {name: files.read(name) for name in (*sources, *NOTICES)}


def project(version, pins):
    return f"""[build-system]
requires = ['setuptools', 'wheel']
build-backend = 'setuptools.build_meta'

[project]
name = '{NAME}'
version = '{version}'
requires-python = '>=3.14,<3.15'
license = 'GPL-2.0-only'
license-files = ['LICENSE', 'NOTICE.md', 'CHANGES.md', 'licenses/*.txt']
dependencies = {json.dumps([pins[name] for name in DIRECT])}

[tool.setuptools.packages.find]
include = ['piarun*']
"""


def python_at(folder):
    return folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def fresh(folder):
    venv.EnvBuilder(with_pip=True).create(folder)
    return python_at(folder)


def install(python, wheelhouse, *options):
    return run([python, '-I', '-m', 'pip', '--isolated', 'install', '--no-index', '--no-cache-dir',
                '--find-links', wheelhouse, *options])


def verify_wheel(wheel, snapshot_files):
    with ZipFile(wheel) as archive:
        members = archive.namelist()
        payload = [name for name in members if '.dist-info/' not in name]
        expected = {name for name in snapshot_files if name.startswith('piarun/')}
        if len(payload) != len(expected) or set(payload) != expected:
            raise ValueError('Wheel contains missing, duplicate or unexpected package files')
        for name in expected:
            if archive.read(name) != snapshot_files[name]:
                raise ValueError(f'Wheel source differs from the committed snapshot: {name}')
        for notice in NOTICES:
            paths = [name for name in members if name.endswith(f'.dist-info/licenses/{notice}')]
            if len(paths) != 1 or archive.read(paths[0]) != snapshot_files[notice]:
                raise ValueError(f'Wheel lost notice: {notice}')
    return len(expected)


def verify_sdist(sdist, snapshot_files, project_text):
    expected = {**snapshot_files, 'pyproject.toml': project_text.encode()}
    metadata = {'PKG-INFO', 'setup.cfg', *(f'piarun_azure_prototype.egg-info/{name}' for name in
                ('PKG-INFO', 'SOURCES.txt', 'dependency_links.txt', 'requires.txt', 'top_level.txt'))}
    with tarfile.open(sdist) as archive:
        members = [member for member in archive.getmembers() if not member.isdir()]
        payload = {member.name.split('/', 1)[-1]: member for member in members}
        if len(payload) != len(members) or not all(member.isfile() for member in members):
            raise ValueError('Source distribution contains duplicate paths or non-file members')
        if not expected.keys() <= payload.keys() <= expected.keys() | metadata:
            raise ValueError('Source distribution has an unexpected file manifest')
        for name, content in expected.items():
            with archive.extractfile(payload[name]) as saved:
                if saved.read() != content:
                    raise ValueError(f'Source distribution differs from the committed snapshot: {name}')


def build(python, folder, revision, order, pins):
    version = f'0.0.0.dev{order}+g{revision[:12]}'
    sources = snapshot(revision)
    tree = folder / 'source'
    for name, content in sources.items():
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    project_text = project(version, pins)
    (tree / 'pyproject.toml').write_text(project_text, encoding='utf-8', newline='')
    packages = folder / 'packages'
    packages.mkdir()
    run([python, '-I', '-m', 'build', '--no-isolation', '--sdist', '--outdir', packages, tree])
    sdist, = packages.glob('*.tar.gz')
    verify_sdist(sdist, sources, project_text)
    run([python, '-I', '-m', 'pip', '--isolated', 'wheel', '--no-index', '--no-cache-dir',
         '--no-build-isolation', '--no-deps', '--wheel-dir', packages, sdist], cwd=folder)
    wheel, = packages.glob('*.whl')
    count = verify_wheel(wheel, sources)
    artifacts = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (wheel, sdist)}
    return wheel, version, {'revision': revision, 'package_files': count, 'sha256': artifacts}


def smoke_inputs(folder):
    tool = folder / 'pci09a_azure_artifact_smoke.py'
    shutil.copyfile(Path(__file__).with_name(tool.name), tool)
    for name in FIXTURES:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    return tool


def exercise(folder, wheelhouse, updates):
    python = fresh(folder / 'runtime')
    smoke = smoke_inputs(folder)
    saved = folder / 'synthetic-reports'
    saved.mkdir()
    reports = []
    steps = (('install', updates[0], ()), ('upgrade', updates[1], ('--upgrade',)),
             ('rollback', updates[0], ('--force-reinstall', '--no-deps')))
    for name, (wheel, version, _), change in steps:
        install(python, wheelhouse, '-c', ROOT / 'constraints/combined-py314.txt', *change, wheel)
        run([python, '-I', '-m', 'pip', '--isolated', 'check'], cwd=folder)
        result = run([python, '-I', '-B', smoke, version, saved], cwd=folder)
        reported = json.loads(result.splitlines()[-1])
        if reported['previous_reports_replayed'] != (0 if name == 'install' else 2):
            raise ValueError(f'{name}: unexpected count of previous-version reports')
        reports.append({'step': name, **reported})
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wheelhouse', type=Path, required=True)
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--candidate', default='HEAD')
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14):
        parser.error('This prototype targets Python 3.14')
    wheelhouse = args.wheelhouse.resolve(strict=True)
    revisions = [run(['git', 'rev-parse', '--verify', '--end-of-options', f'{rev}^{{commit}}']).decode().strip()
                 for rev in (args.baseline, args.candidate)]
    pins = dict((line.partition('==')[0], line.strip()) for line in
                (ROOT / 'constraints/combined-py314.txt').read_text(encoding='utf-8').splitlines() if '==' in line)
    with tempfile.TemporaryDirectory(prefix='pci09a-artifact-') as name:
        work = Path(name)
        builder = fresh(work / 'builder')
        install(builder, wheelhouse, '-r', ROOT / 'constraints/build-py314.txt')
        updates = [build(builder, work / str(order), revision, order, pins)
                   for order, revision in enumerate(revisions, 1)]
        reports = exercise(work, wheelhouse, updates)
        print(json.dumps({'artifacts': [artifact for _, _, artifact in updates], 'smoke': reports}, sort_keys=True))


if __name__ == '__main__':
    main()
