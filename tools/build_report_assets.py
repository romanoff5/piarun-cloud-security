"""Verify or rebuild the third-party report assets in includes.zip from a pinned manifest.

``--check`` (offline, default) proves that the archive holds exactly the files
in ``report_assets.json`` with the recorded SHA-256 digests.

``--build DIR`` replaces the npm-sourced files. DIR holds the tarballs created by
``npm pack --ignore-scripts <package>@<version>``; each one must match the
integrity value npm publishes. Nothing is downloaded or executed by this tool.
"""

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'tools' / 'report_assets.json'
ARCHIVE = ROOT / 'ScoutSuite' / 'output' / 'data' / 'includes.zip'
TIMESTAMP = (2026, 1, 1, 0, 0, 0)  # Fixed, so equal inputs give an identical archive.


def read_manifest(path=MANIFEST):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify(manifest, archive=ARCHIVE):
    """Return every difference between the archive and its manifest."""
    with zipfile.ZipFile(archive) as bundle:
        actual = {info.filename: hashlib.sha256(bundle.read(info)).hexdigest()
                  for info in bundle.infolist() if not info.is_dir()}
    expected = {name: entry['sha256'] for name, entry in manifest['files'].items()}
    problems = ['missing: ' + name for name in sorted(expected.keys() - actual.keys())]
    problems += ['not in manifest: ' + name for name in sorted(actual.keys() - expected.keys())]
    problems += ['digest mismatch: ' + name for name in sorted(expected.keys() & actual.keys())
                 if expected[name] != actual[name]]
    return problems


def package_member(tarball, package, member):
    """Read one member after checking the whole tarball against npm's integrity value."""
    content = Path(tarball).read_bytes()
    digest = 'sha512-' + base64.b64encode(hashlib.sha512(content).digest()).decode('ascii')
    if digest != package['integrity']:
        raise ValueError('Integrity mismatch: ' + Path(tarball).name)
    with tarfile.open(fileobj=io.BytesIO(content), mode='r:gz') as release:
        return release.extractfile(member).read()


def build(manifest, tarballs, archive=ARCHIVE):
    """Rebuild in memory and replace the archive only when every digest matches."""
    with zipfile.ZipFile(archive) as bundle:
        retained = {info.filename: bundle.read(info) for info in bundle.infolist() if not info.is_dir()}
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, entry in sorted(manifest['files'].items()):
            if 'package' in entry:
                package = manifest['packages'][entry['package']]
                tarball = Path(tarballs) / '{}-{}.tgz'.format(entry['package'], package['version'])
                content = package_member(tarball, package, entry['member'])
            else:
                content = retained[name]
            if hashlib.sha256(content).hexdigest() != entry['sha256']:
                raise ValueError('Digest mismatch: ' + name)
            info = zipfile.ZipInfo(name, TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, content)
    Path(archive).write_bytes(output.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check', action='store_true', help='Verify the archive (default)')
    action.add_argument('--build', type=Path, metavar='DIR', help='Rebuild from npm tarballs in DIR')
    args = parser.parse_args()
    manifest = read_manifest()
    if args.build:
        build(manifest, args.build)
    problems = verify(manifest)
    if problems:
        raise SystemExit('Report assets do not match the manifest:\n' + '\n'.join(problems))
    print('Report assets match the manifest: %d files' % len(manifest['files']))


if __name__ == '__main__':
    main()
