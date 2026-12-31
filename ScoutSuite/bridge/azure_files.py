"""Puts the files of a report in place together. A failure leaves every earlier file as it was."""
import contextlib
import os
import shutil
import stat
import tempfile
from pathlib import Path

from ScoutSuite.core import console


@contextlib.contextmanager
def staged(folder):
    """A folder to write into. At the end its files take their places in folder, all of them or none."""
    folder.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.staged-', dir=folder))
    new, earlier = stage / 'new', stage / 'earlier'
    try:
        new.mkdir()
        yield new
        _take_places(new, folder, earlier)
    except BaseException:
        if _files_in(earlier):
            console.print_error(f'Earlier files could not be put back. They are in {earlier}')
        else:
            _discard(stage)
        raise
    _discard(stage)


def _files_in(folder):
    """Those of the subfolders first. The page is at the top, so it never stands beside older results."""
    return sorted((path for path in folder.rglob('*') if path.is_file()), key=lambda path: (-len(path.parts), path))


def _take_places(new, folder, earlier):
    """Each file is replaced in one step, so that a killed process leaves whole files. Copies of the earlier ones undo it."""
    begun = []
    try:
        for source in _files_in(new):
            name = source.relative_to(new)
            target, copy = folder / name, earlier / name
            target.parent.mkdir(parents=True, exist_ok=True)
            copy.parent.mkdir(parents=True, exist_ok=True)
            begun.append((source, target, copy, target.exists()))
            if target.exists():
                shutil.copy2(target, copy)
            os.replace(source, target)
    except BaseException:
        for entry in reversed(begun):
            _put_back(*entry)
        raise


def _put_back(source, target, copy, existed):
    """What cannot be put back stays as a copy, and staged() says where."""
    with contextlib.suppress(OSError):
        if source.exists():  # It did not take its place, so the earlier file is still there.
            _remove(copy)
        elif existed:
            os.replace(copy, target)
        else:
            target.unlink(missing_ok=True)


def _remove(path):
    """A copy of a read-only file is read-only, and Windows does not delete such a file."""
    if path.exists():
        path.chmod(stat.S_IREAD | stat.S_IWRITE)
        path.unlink()


def _discard(stage):
    for path in _files_in(stage):
        with contextlib.suppress(OSError):
            _remove(path)
    shutil.rmtree(stage, ignore_errors=True)
