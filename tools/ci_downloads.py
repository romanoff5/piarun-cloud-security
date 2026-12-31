"""Files that the CI downloads during its online setup. Each one is fixed by its SHA-256."""
import hashlib
from pathlib import Path
import stat
import tarfile
import urllib.request
import zipfile


def fetch(url, digest, target):
    """Download one file. A file with another digest is an error and is never opened."""
    with urllib.request.urlopen(url, timeout=120) as response:
        content = response.read()
    found = hashlib.sha256(content).hexdigest()
    if found != digest:
        raise RuntimeError(f'{url}: the SHA-256 is {found}, expected {digest}')
    Path(target).write_bytes(content)
    return Path(target)


def take_binary(archive, name, target):
    """Copy one program out of an archive."""
    if archive.suffix == '.zip':
        with zipfile.ZipFile(archive) as release:
            target.write_bytes(release.read(name))
    else:
        with tarfile.open(archive) as release:
            target.write_bytes(release.extractfile(name).read())
    target.chmod(0o755)


def unpack(archive, folder):
    """Unpack a ZIP file and keep the right to run its programs, which zipfile drops."""
    with zipfile.ZipFile(archive) as release:
        for member in release.infolist():
            path = Path(release.extract(member, folder))
            mode = (member.external_attr >> 16) & 0o777
            if mode and path.is_file():
                path.chmod(mode | stat.S_IRUSR | stat.S_IWUSR)
