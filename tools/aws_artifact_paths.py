"""Safe reading of untrusted archives and manifests: paths, duplicates, links, bounded streaming."""
import hashlib
import json
import re
import tarfile
import zipfile

CHUNK = 1 << 20  # 1 MiB, so a large member costs bounded memory
MAX_MEMBER = 512 << 20  # 512 MiB per member, so one entry cannot exhaust memory
MAX_TOTAL = 2048 << 20  # 2 GiB per archive, so a zip bomb cannot run away
SAFE_NAME = re.compile(r'^[A-Za-z0-9_][A-Za-z0-9._/-]*$')


def sha256(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(CHUNK), b''):
        digest.update(chunk)
    return digest.hexdigest()


def check_path(name):
    """The canonical POSIX path of one member name, or raise ValueError. No absolute, traversal, drive or UNC paths."""
    if not SAFE_NAME.match(name) or name.endswith(('/', '.')):
        raise ValueError(f'unsafe member name: {name!r}')
    parts = name.split('/')
    if any(part in ('', '..', '.') for part in parts) or '//' in name or '\\' in name or ':' in name:
        raise ValueError(f'unsafe member name: {name!r}')
    return '/'.join(parts)


def strip_sdist_prefix(name):
    """The path inside the single top-level distribution folder of an sdist, or ValueError when there is none."""
    head, sep, rest = name.partition('/')
    if not sep or not rest:
        raise ValueError(f'sdist must have one top-level folder: {name!r}')
    return rest


def _add(members, names, name, size, data):
    """One member into the inventory, rejecting duplicates and case collisions."""
    path = check_path(name)
    lowered = path.lower()
    if path in names or lowered in {entry['path'].lower() for entry in members}:
        raise ValueError(f'duplicate or case-colliding member: {name!r}')
    if size > MAX_MEMBER:
        raise ValueError(f'member too large: {name!r} ({size} bytes)')
    names.add(path)
    members.append({'path': path, 'size': size, 'data': data})


def _stream_hash(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as raw:
        for chunk in iter(lambda: raw.read(CHUNK), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read_wheel(path):
    """{members, archive_sha256} of a wheel: every regular file, streamed, nothing extracted."""
    members, names = [], set()
    with zipfile.ZipFile(path) as archive:
        total = 0
        for info in archive.infolist():
            if info.is_dir():
                continue
            if info.flag_bits & 0x1:
                raise ValueError(f'encrypted member: {info.filename!r}')
            with archive.open(info) as stream:
                data = stream.read(MAX_MEMBER + 1)
            if len(data) > MAX_MEMBER:
                raise ValueError(f'member too large: {info.filename!r}')
            total += len(data)
            if total > MAX_TOTAL:
                raise ValueError('archive too large in total')
            _add(members, names, info.filename, len(data), data)
    return {'members': members, 'archive_sha256': _stream_hash(path)}


def read_sdist(path):
    """{members, archive_sha256} of a source distribution: regular files only, links rejected, one root folder."""
    members, names = [], set()
    with tarfile.open(path) as archive:
        total = 0
        for member in archive:
            if member.isdir():
                continue
            if not member.isfile():
                raise ValueError(f'unsupported archive entry: {member.name!r} (type {member.type!r})')
            stream = archive.extractfile(member)
            data = stream.read(MAX_MEMBER + 1)
            if len(data) > MAX_MEMBER:
                raise ValueError(f'member too large: {member.name!r}')
            total += len(data)
            if total > MAX_TOTAL:
                raise ValueError('archive too large in total')
            _add(members, names, strip_sdist_prefix(member.name), len(data), data)
    return {'members': members, 'archive_sha256': _stream_hash(path)}


def read_manifest(path):
    """{members, archive_sha256, hash_source} of a JSON export manifest: {path: {size, sha256}} of a directory."""
    document = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(document, dict) or not isinstance(document.get('files'), dict):
        raise ValueError('manifest must be an object with a "files" mapping')
    members, names = [], set()
    for name, entry in sorted(document['files'].items()):
        if not isinstance(entry, dict):
            raise ValueError(f'manifest entry is not an object: {name!r}')
        size, digest = entry.get('size'), entry.get('sha256')
        if not isinstance(size, int) or size < 0 or not isinstance(digest, str):
            raise ValueError(f'manifest entry lacks size or sha256: {name!r}')
        _add(members, names, name, size, None)  # Content lives outside; the manifest hash is the supplied one.
    for member in members:
        member['sha256'] = document['files'][member['path']]['sha256']
    return {'members': members, 'archive_sha256': None, 'hash_source': 'manifest-supplied'}