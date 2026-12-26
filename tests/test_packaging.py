"""Dependency contracts, checked without downloading or building in pytest."""

import importlib.metadata
import re
import sys
import tomllib

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from setuptools import find_namespace_packages

from tests.fixtures import ROOT


def requirements(path):
    result = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line.startswith('-r '):
            result.extend(requirements(path.parent / line[3:]))
        elif line and not line.startswith('#'):
            result.append(Requirement(line))
    return result


def test_requirement_syntax_and_default_install_contract():
    default = requirements(ROOT / 'requirements.txt')
    env = dict(default_environment(), extra='')
    active = [req for req in default if req.marker is None or req.marker.evaluate(env)]
    assert len(active) == 49
    requirements(ROOT / 'dev-requirements.txt')
    core = requirements(ROOT / 'requirements-core.txt')
    aws = requirements(ROOT / 'requirements-aws.txt')
    declared = {}
    for req in default:
        declared.setdefault(canonicalize_name(req.name), []).append(req)
    for req in core + aws:
        assert req in declared[canonicalize_name(req.name)]
    assert 'policyuniverse' in {canonicalize_name(req.name) for req in core}
    metadata = tomllib.loads((ROOT / 'pyproject.toml').read_text())
    assert metadata['project']['scripts']['scout'] == 'ScoutSuite.__main__:run_from_cli'
    assert metadata['project']['scripts']['scout-report'] == 'ScoutSuite.report_tools:main'


def test_aws_core_constraints_cover_transitive_requirements():
    runtime = f'py{sys.version_info.major}{sys.version_info.minor}'
    constraints = {canonicalize_name(req.name): req
                   for req in requirements(ROOT / 'constraints' / f'aws-core-{runtime}.txt')}
    # Check the installed platform's complete graph. The suite is run on both
    # Windows and Linux; foreign-platform distributions are not faked or skipped.
    env = dict(default_environment(), extra='')
    pending = requirements(ROOT / 'requirements-aws.txt')
    seen = set()
    while pending:
        req = pending.pop()
        if req.marker and not req.marker.evaluate(env):
            continue
        name = canonicalize_name(req.name)
        pinned = constraints[name]
        assert pinned.marker is None or pinned.marker.evaluate(env)
        specifier, = pinned.specifier
        assert specifier.operator == '==' and '*' not in specifier.version
        assert specifier.version in req.specifier
        if name not in seen:
            seen.add(name)
            pending.extend(Requirement(text) for text in importlib.metadata.requires(name) or [])


def test_both_packages_are_shipped_completely():
    """The CI builds and installs them; tools/verify_distribution.py then compares every file."""
    find = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['tool']['setuptools']['packages']['find']
    found = set(find_namespace_packages(str(ROOT), include=find['include']))
    assert {name.partition('.')[0] for name in found} == {'ScoutSuite', 'piarun'}
    folders = {path.parent.relative_to(ROOT).as_posix().replace('/', '.') for path in (ROOT / 'piarun').rglob('*.py')}
    assert folders and folders <= found
    assert 'recursive-include piarun *.py' in (ROOT / 'MANIFEST.in').read_text(encoding='utf-8')


def test_the_container_is_built_from_the_same_files():
    """A file that .dockerignore holds back ends the build."""
    dockerfile = (ROOT / 'docker/Dockerfile-base').read_text(encoding='utf-8')
    copied = {name.removeprefix('./') for line in re.findall(r'^COPY (.+)$', dockerfile, re.MULTILINE) for name in line.split()[:-1]}
    allowed = {line[1:].rstrip('/') for line in (ROOT / '.dockerignore').read_text(encoding='utf-8').split() if line[0] == '!'}
    assert {'ScoutSuite', 'piarun', 'licenses', 'LICENSE', 'NOTICE.md', 'CHANGES.md'} <= copied
    assert copied - allowed == set()
