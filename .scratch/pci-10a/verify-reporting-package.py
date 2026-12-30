"""Build and smoke-test a private KSPM candidate wheel with local tools and dependencies."""

import argparse
from email import message_from_bytes
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
_PATHS = (
    'piarun/*.py', 'piarun/contracts/*.py', 'piarun/engine/*.py', 'piarun/model/*.py', 'piarun/rules/*.py',
    'piarun/providers/__init__.py', 'piarun/providers/contract.py',
    'piarun/providers/kubernetes/*.py', 'piarun/rules/kubernetes/*.py',
    'tests/pci_10a_schema1_candidate.py', 'tests/pci_10a_compact_candidate.py', 'tests/pci_10a_archive_candidate.py',
    'tests/pci_10a_member_candidate.py', 'tests/pci_10a_cli_candidate.py', 'LICENSE', 'NOTICE.md',
)
_EXPECTED_FILES = {
    'pci_10a_schema1_candidate.py', 'pci_10a_compact_candidate.py', 'pci_10a_archive_candidate.py',
    'pci_10a_member_candidate.py', 'pci_10a_cli_candidate.py',
    'piarun/providers/kubernetes/provider.py',
    'piarun/providers/kubernetes/transport.py', 'piarun/rules/kubernetes/workloads.py',
}
_PROJECT = """[build-system]
requires = ["setuptools==84.2.1"]
build-backend = "setuptools.build_meta"

[project]
name = "piarun-kspm-reporting-test"
version = "0.0.0"
requires-python = "==3.14.*"
dependencies = ["kubernetes==37.0.3"]
license = "GPL-2.0-only"
license-files = ["LICENSE", "NOTICE.md"]

[tool.setuptools]
py-modules = [
    "pci_10a_schema1_candidate", "pci_10a_compact_candidate", "pci_10a_archive_candidate",
    "pci_10a_member_candidate", "pci_10a_cli_candidate",
]

[tool.setuptools.packages.find]
include = ["piarun*"]
namespaces = true
"""
_NO_NETWORK = """
import socket

def forbidden(*args, **kwargs):
    raise AssertionError('The candidate artifact check attempted network access')

socket.socket.connect = socket.socket.connect_ex = socket.getaddrinfo = forbidden
"""
_BUILD = _NO_NETWORK + """
from importlib.metadata import version
import sys
from setuptools.build_meta import build_wheel

assert version('setuptools') == '84.2.1'
build_wheel(sys.argv[1])
"""
_INSTALLED = _NO_NETWORK + """
from importlib.abc import MetaPathFinder
from importlib.metadata import distribution, version
from pathlib import Path
import sys

class ForbidProviders(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        names = ('ScoutSuite', 'piarun.providers.aws', 'piarun.providers.azure', 'piarun.providers.gcp')
        if any(fullname == name or fullname.startswith(name + '.') for name in names):
            raise AssertionError('Unexpected provider import')

sys.meta_path.insert(0, ForbidProviders())
target = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(target))
import pci_10a_archive_candidate as archive
import pci_10a_cli_candidate as cli
import pci_10a_compact_candidate as compact
import pci_10a_member_candidate as member
import pci_10a_schema1_candidate as candidate
import piarun
from piarun.contracts import schema_1
from piarun.model import CheckedItem, Evidence, Finding, Level, Outcome, Place, Results, RuleText, Run
from piarun.providers.kubernetes.provider import KubernetesProvider
from piarun.providers.kubernetes.transport import SdkTransport
from piarun.rules.kubernetes.workload_profile import WorkloadProfile
from piarun.rules.kubernetes.workloads import workload_rules

assert Path(piarun.__file__).is_relative_to(target)
assert all(Path(module.__file__).is_relative_to(target) for module in (candidate, archive, cli, compact, member))
assert distribution('piarun-kspm-reporting-test').requires == ['kubernetes==37.0.3']
assert version('kubernetes') == '37.0.3'
assert 'workloads' in KubernetesProvider.permissions
assert SdkTransport.__module__ == 'piarun.providers.kubernetes.transport'
assert len(workload_rules(WorkloadProfile(37))) == 20
schema_1.write_finding, schema_1.read_finding = candidate.write_candidate, candidate.read_candidate
account = Place('kubernetes', 'synthetic')
cluster = Place('kubernetes', account.account, 'cluster', 'global')
checks = tuple(CheckedItem(cluster, Outcome.UNKNOWN, Evidence({'marker': i}, 'synthetic'), 'version', f'item-{i}')
               for i in range(2))
finding = Finding('cluster', 'KSPM-test', Level.WARNING, RuleText('synthetic'), checks)
report = Results(account, Run('2026-12-30', '1', 'candidate'), ('cluster',), findings=(finding,))
assert schema_1.from_schema_1(schema_1.to_schema_1(report)).results.findings[0].numbers.unknown == 2
"""


def _offline_run(python, *args, root):
    env = {**os.environ, 'PIP_CONFIG_FILE': os.devnull, 'PIP_NO_INDEX': '1', 'PIP_DISABLE_PIP_VERSION_CHECK': '1'}
    subprocess.run([str(python), '-I', '-B', *args], cwd=root, env=env, check=True, timeout=60)


def _stage(source):
    modules = set()
    for pattern in _PATHS:
        for file in ROOT.glob(pattern):
            path = file.relative_to(ROOT)
            target = source / (file.name if path.parts[0] == 'tests' else path)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, target)
            if target.suffix == '.py':
                modules.add(target.relative_to(source).as_posix())
    (source / 'pyproject.toml').write_text(_PROJECT, encoding='utf-8')
    return modules


def _verify_wheel(wheel, modules):
    with ZipFile(wheel) as archive:
        names = archive.namelist()
        metadata_path, = [name for name in names if name.endswith('.dist-info/METADATA')]
        metadata = message_from_bytes(archive.read(metadata_path))
        assert metadata.get_all('Requires-Dist') == ['kubernetes==37.0.3']
        packaged = {name for name in names if '.dist-info/' not in name}
        assert _EXPECTED_FILES <= packaged and packaged == modules
        assert len(names) == len(set(names))
        assert all(any(name.endswith(f'/licenses/{file}') for name in names) for file in ('LICENSE', 'NOTICE.md'))
        assert not any(name.endswith('/entry_points.txt') for name in names)
    return len(names)


def verify(builder, runtime):
    builder, runtime = (python.resolve(strict=True) for python in (builder, runtime))
    with TemporaryDirectory(prefix='piarun-kspm-wheel-') as directory:
        work = Path(directory)
        source, wheels, installed = (work / name for name in ('source', 'wheels', 'installed'))
        modules = _stage(source)
        _offline_run(builder, '-c', _BUILD, str(wheels), root=source)
        wheel, = wheels.glob('*.whl')
        files = _verify_wheel(wheel, modules)
        _offline_run(runtime, '-m', 'pip', '--isolated', '--disable-pip-version-check', 'install', '--no-index',
                     '--no-deps', '--no-compile', '--target', str(installed), str(wheel), root=work)
        _offline_run(runtime, '-c', _INSTALLED, str(installed), root=work)
    print(f'Isolated candidate wheel: {files} entries; installed imports and finding round trip passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--builder', type=Path, required=True)
    parser.add_argument('--runtime', type=Path, required=True)
    arguments = parser.parse_args()
    verify(arguments.builder, arguments.runtime)
