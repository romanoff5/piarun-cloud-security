"""Standalone, read-only verifier of an AWS-only artifact: wheel, sdist or a directory export manifest.

Usage:
    python tools/verify_aws_artifact.py wheel dist/piarun-1.0-py3-none-any.whl
    python tools/verify_aws_artifact.py sdist dist/piarun-1.0.tar.gz
    python tools/verify_aws_artifact.py manifest export.json

Stdlib only. It never imports the inspected package, never extracts an archive onto the filesystem, and runs no
code from it. Exit 0 when the artifact passes, 1 when any check fails. The JSON evidence goes to stdout (or
--output); it is deterministic for identical inputs.

The contract is provisional: see tools/aws_artifact_contract.py and .scratch/pci-08/spec.md section 5.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.aws_artifact_checks import metadata_problems, notice_problems, payload_problems  # noqa: E402
from tools.aws_artifact_contract import SCHEMA  # noqa: E402
from tools.aws_artifact_paths import read_manifest, read_sdist, read_wheel  # noqa: E402

READERS = {'wheel': read_wheel, 'sdist': read_sdist, 'manifest': read_manifest}
LIMITATIONS = (
    'Requires-Dist/PKG-INFO verification covers declared dependencies only, not the resolved transitive closure '
    'or a container SBOM (T48-06/T48-08 own those)',
    'Static import scanning finds prohibited and dynamic imports in payload source; it does not prove independent '
    'authorship, and renamed or reformatted inherited code needs separate provenance evidence',
    'Manifest inputs verify supplied hashes and paths only; they are not equivalent to inspecting a real container '
    'filesystem',
    'Nested archives are rejected, never inspected',
    'The allowlist is provisional until T48-03; the sdist tests, distribution name and viewer asset decisions '
    '(OD-48-1, OD-48-2, Q-1) are not resolved here',
)


def _member_evidence(member):
    """One member of the canonical manifest: path, size and the SHA-256 of its content."""
    content = member['data']
    return {'path': member['path'], 'size': member['size'],
            'sha256': member['sha256'] if content is None else hashlib.sha256(content).hexdigest()}


def verify(kind, path):
    """The deterministic evidence document of one artifact: status, problems, limitations and member hashes."""
    source = read_manifest(path) if kind == 'manifest' else READERS[kind](path)
    members = source['members']
    problems = payload_problems(members, kind) + metadata_problems(members, kind) + notice_problems(members, kind)
    return {
        'schema': SCHEMA,
        'artifact': {'type': kind, 'sha256': source['archive_sha256'],
                     'hash_source': source.get('hash_source', 'calculated-from-content')},
        'status': 'pass' if not problems else 'fail',
        'problems': problems,
        'limitations': list(LIMITATIONS),
        'members': [_member_evidence(member) for member in sorted(members, key=lambda member: member['path'])],
    }


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kind', choices=tuple(READERS))
    parser.add_argument('path', type=Path)
    parser.add_argument('--output', type=Path, help='write the JSON evidence here instead of stdout')
    options = parser.parse_args(arguments)
    try:
        evidence = verify(options.kind, options.path)
    except (OSError, ValueError, KeyError) as error:
        evidence = {'schema': SCHEMA, 'artifact': {'type': options.kind, 'sha256': None},
                    'status': 'fail', 'problems': [str(error)], 'limitations': list(LIMITATIONS), 'members': []}
    text = json.dumps(evidence, indent=2) + '\n'
    if options.output:
        options.output.write_text(text, encoding='utf-8', newline='\n')
    else:
        sys.stdout.write(text)
    return 1 if evidence['status'] != 'pass' else 0


if __name__ == '__main__':
    sys.exit(main())