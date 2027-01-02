"""Synthetic tests for the AWS-only artifact verifier foundation: contract, paths, checks."""
import json
import tarfile
import tempfile
import zipfile
from pathlib import Path

import pytest

from tools.aws_artifact_checks import dependency_problems, entry_point_problems, import_problems, normalise
from tools.aws_artifact_contract import NOTICES, PAYLOAD_AREAS, PROVIDER_FOLDERS, PROHIBITED_DEPENDENCIES, SCHEMA
from tools.aws_artifact_paths import check_path, read_manifest, strip_sdist_prefix
from tools.verify_aws_artifact import verify


def test_dependency_normalisation():
    """PEP 503: lower case, runs of separators become one hyphen."""
    assert normalise('Django') == 'django'
    assert normalise('zope.interface') == 'zope-interface'
    assert normalise('Foo_Bar--Baz') == 'foo-bar-baz'


def test_dependency_problems_detects_prohibited():
    """Prohibited dependencies are detected with markers and extras."""
    found = dependency_problems(['azure-identity==1.0', 'google-auth>=2.0', 'boto3[crt]'])
    assert len(found) == 2 and 'azure-identity' in found[0] and 'google-auth' in found[1]


def test_dependency_problems_allows_allowed():
    """The AWS closure and asyncio-throttle are allowed."""
    assert dependency_problems(['boto3==1.0', 'botocore==1.0', 'asyncio-throttle==0.1']) == []


def test_entry_points_detect_prohibited():
    """Entry points into ScoutSuite or an inactive provider are prohibited."""
    found = entry_point_problems('[console_scripts]\nscout = ScoutSuite.__main__:run\nazure = azure.core:main\n')
    assert len(found) == 2


def test_import_problems_detects_forbidden():
    """Forbidden and dynamic imports are detected."""
    found = import_problems('import ScoutSuite\nfrom azure.core import Client\n__import__("boto3")')
    assert len(found) == 3


def test_import_problems_allows_clean():
    """The AWS closure and stdlib are allowed."""
    assert import_problems('import boto3\nimport botocore.session\nimport os') == []


@pytest.mark.parametrize('name,valid', [
    ('foo/bar.py', True), ('foo/../bar.py', False), ('/absolute/path', False), ('C:\\Users\\file.txt', False),
    ('\\\\server\\share', False), ('foo//bar.py', False), ('foo/./bar.py', False), ('foo\\bar.py', False),
    ('foo:bar', False), ('', False), ('foo/.', False),
])
def test_check_path(name, valid):
    """Canonical path validation: no absolute, traversal, drive, UNC, backslash, colon or empty."""
    if valid:
        assert check_path(name) == name
    else:
        with pytest.raises(ValueError, match='unsafe member name'):
            check_path(name)


def test_strip_sdist_prefix():
    """An sdist has one top-level folder."""
    assert strip_sdist_prefix('piarun-1.0/piarun/__init__.py') == 'piarun/__init__.py'
    with pytest.raises(ValueError):
        strip_sdist_prefix('no-folder')


def test_read_wheel():
    """A synthetic wheel with a clean payload passes."""
    with tempfile.TemporaryDirectory() as folder:
        wheel = Path(folder) / 'test.whl'
        with zipfile.ZipFile(wheel, 'w') as archive:
            archive.writestr('piarun/__init__.py', '')
            archive.writestr('piarun/providers/aws/__init__.py', '')
            archive.writestr('piarun-1.0.dist-info/METADATA', 'Name: piarun\nRequires-Dist: boto3\n')
            archive.writestr('piarun-1.0.dist-info/RECORD', '')
            archive.writestr('LICENSE', 'MIT')
            archive.writestr('NOTICE.md', 'Notice')
            archive.writestr('CHANGES.md', 'Changes')
            archive.writestr('licenses/Apache-2.0.txt', 'Apache')
        evidence = verify('wheel', wheel)
        assert evidence['schema'] == SCHEMA and evidence['status'] == 'pass'


def test_read_wheel_detects_prohibited_payload():
    """Planted Azure provider, ScoutSuite and missing notices fail."""
    with tempfile.TemporaryDirectory() as folder:
        wheel = Path(folder) / 'bad.whl'
        with zipfile.ZipFile(wheel, 'w') as archive:
            archive.writestr('piarun/__init__.py', '')
            archive.writestr('piarun/providers/azure/__init__.py', '')
            archive.writestr('ScoutSuite/__init__.py', '')
            archive.writestr('reference/secret.py', '')
            archive.writestr('piarun-1.0.dist-info/METADATA', 'Name: piarun\n')
        evidence = verify('wheel', wheel)
        assert evidence['status'] == 'fail' and len(evidence['problems']) > 0


def test_read_sdist_detects_missing_notice():
    """An sdist without NOTICE.md fails."""
    with tempfile.TemporaryDirectory() as folder:
        sdist = Path(folder) / 'test.tar.gz'
        with tarfile.open(sdist, 'w:gz') as archive:
            def add(name, data):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, __import__('io').BytesIO(data))
            add('piarun-1.0/piarun/__init__.py', b'')
            add('piarun-1.0/PKG-INFO', b'Name: piarun\n')
        evidence = verify('sdist', sdist)
        assert evidence['status'] == 'fail' and any('NOTICE.md' in p for p in evidence['problems'])


def test_read_sdist_clean_passes():
    """A clean sdist with all required files passes."""
    with tempfile.TemporaryDirectory() as folder:
        sdist = Path(folder) / 'clean.tar.gz'
        with tarfile.open(sdist, 'w:gz') as archive:
            def add(name, data):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, __import__('io').BytesIO(data))
            add('piarun-1.0/piarun/__init__.py', b'')
            add('piarun-1.0/piarun/providers/aws/__init__.py', b'')
            add('piarun-1.0/PKG-INFO', b'Name: piarun\nRequires-Dist: boto3\n')
            add('piarun-1.0/LICENSE', b'MIT')
            add('piarun-1.0/NOTICE.md', b'Notice')
            add('piarun-1.0/CHANGES.md', b'Changes')
            add('piarun-1.0/licenses/Apache-2.0.txt', b'Apache')
        evidence = verify('sdist', sdist)
        assert evidence['status'] == 'pass', f"Unexpected: {evidence['problems']}"


def test_read_manifest_detects_case_collision():
    """A manifest with case-colliding paths fails."""
    with tempfile.TemporaryDirectory() as folder:
        manifest = Path(folder) / 'export.json'
        manifest.write_text(json.dumps({'files': {'piarun/Module.py': {'size': 0, 'sha256': 'a' * 64},
                                                  'piarun/module.py': {'size': 0, 'sha256': 'b' * 64}}}), encoding='utf-8')
        with pytest.raises(ValueError, match='duplicate or case-colliding'):
            read_manifest(manifest)


def test_read_manifest_clean():
    """A clean manifest with supplied hashes passes path and notice checks."""
    with tempfile.TemporaryDirectory() as folder:
        manifest = Path(folder) / 'export.json'
        manifest.write_text(json.dumps({'files': {'piarun/__init__.py': {'size': 0, 'sha256': 'a' * 64},
                                                  'piarun-1.0.dist-info/METADATA': {'size': 10, 'sha256': 'f' * 64},
                                                  'LICENSE': {'size': 3, 'sha256': 'b' * 64},
                                                  'NOTICE.md': {'size': 6, 'sha256': 'c' * 64},
                                                  'CHANGES.md': {'size': 7, 'sha256': 'd' * 64},
                                                  'licenses/Apache-2.0.txt': {'size': 6, 'sha256': 'e' * 64}}}), encoding='utf-8')
        evidence = verify('manifest', manifest)
        assert evidence['status'] == 'pass', f"Unexpected: {evidence['problems']}"
        assert evidence['artifact']['hash_source'] == 'manifest-supplied'


def test_prohibited_dependencies_complete():
    """The contract prohibits the full set from the spec."""
    assert 'azure' in PROHIBITED_DEPENDENCIES and 'kubernetes' in PROHIBITED_DEPENDENCIES
    assert 'scoutsuite' in PROHIBITED_DEPENDENCIES and 'cherrypy' in PROHIBITED_DEPENDENCIES


def test_provided_provider_folders_complete():
    """All inactive providers are prohibited."""
    for provider in ('azure', 'kubernetes', 'gcp', 'aliyun', 'oci', 'digitalocean'):
        assert provider in PROVIDER_FOLDERS


def test_payload_areas_match_spec():
    """The allowed payload areas are those of PCI-08 spec section 2."""
    assert 'piarun/model/' in PAYLOAD_AREAS and 'piarun/providers/' in PAYLOAD_AREAS
    assert 'piarun/' not in PAYLOAD_AREAS  # No blanket allowlist


def test_mandatory_notices_present():
    """The contract requires the mandatory notices."""
    assert 'LICENSE' in NOTICES and 'NOTICE.md' in NOTICES
    assert 'CHANGES.md' in NOTICES and 'licenses/Apache-2.0.txt' in NOTICES


def test_deterministic_evidence():
    """Two verifications of the same artifact produce identical evidence."""
    with tempfile.TemporaryDirectory() as folder:
        wheel = Path(folder) / 'test.whl'
        with zipfile.ZipFile(wheel, 'w') as archive:
            archive.writestr('piarun/__init__.py', '')
            archive.writestr('piarun-1.0.dist-info/METADATA', 'Name: piarun\nRequires-Dist: boto3\n')
            archive.writestr('LICENSE', 'MIT')
            archive.writestr('NOTICE.md', 'Notice')
            archive.writestr('CHANGES.md', 'Changes')
            archive.writestr('licenses/Apache-2.0.txt', 'Apache')
        assert verify('wheel', wheel) == verify('wheel', wheel)