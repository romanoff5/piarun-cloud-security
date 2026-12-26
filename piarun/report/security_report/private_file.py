"""A new file that only its owner can read, and that appears completely or not at all."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import tempfile

from piarun.report.security_report.problems import ContractError


def _check_target(target: Path, replace: bool) -> None:
    """A link could lead to a place that nobody has named, so it is never written through nor replaced."""
    try:
        found = os.lstat(target)
    except FileNotFoundError:
        return
    if not stat.S_ISREG(found.st_mode):
        raise ContractError('output', 'is a link or a folder')
    if not replace:
        raise FileExistsError(target)


def _write(path: Path, content: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
    with os.fdopen(os.open(path, flags, 0o600), 'wb') as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
    if path.read_bytes() != content:
        raise OSError('The file was not written completely')


def _publish(written: Path, target: Path, replace: bool) -> None:
    """Without permission to replace, a file that somebody created in the meantime wins."""
    if replace:
        os.replace(written, target)
    elif os.name == 'nt':
        os.rename(written, target)  # On Windows it fails if the target exists.
    else:
        os.link(written, target)


def write_private(path: Path, content: bytes, replace: bool = False) -> None:
    """Raises FileExistsError if there is a file and replace is not set. After an error, the earlier file is as it was.

    The file is made in a new folder beside the target that only the owner can open, and is then moved. On POSIX it has mode
    0600. On Windows it keeps the access list of this folder: the owner, administrators and the system.
    """
    target = path.parent.resolve(strict=True) / path.name
    _check_target(target, replace)
    folder = Path(tempfile.mkdtemp(prefix='.security-report-', dir=target.parent))
    try:
        _write(folder / 'file', content)
        _publish(folder / 'file', target, replace)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
