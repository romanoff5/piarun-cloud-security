"""Puts the files of a report in place together. A failure leaves every earlier file as it was."""
import contextlib
import os
import shutil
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
            shutil.rmtree(stage, ignore_errors=True)
        raise
    shutil.rmtree(stage, ignore_errors=True)


def _files_in(folder):
    return sorted(path for path in folder.rglob('*') if path.is_file())


def _take_places(new, folder, earlier):
    """Each file is replaced in one step, so that a killed process leaves whole files. Copies of the earlier ones undo it."""
    taken = []
    try:
        for source in _files_in(new):
            name = source.relative_to(new)
            target, copy = folder / name, earlier / name
            target.parent.mkdir(parents=True, exist_ok=True)
            existed = target.exists()
            if existed:
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, copy)
            taken.append((target, copy if existed else None))
            os.replace(source, target)
    except BaseException:
        _put_back(taken)
        raise


def _put_back(taken):
    """What cannot be put back stays as a copy, and staged() says where."""
    for target, copy in reversed(taken):
        with contextlib.suppress(OSError):
            if copy is None:
                target.unlink(missing_ok=True)
            elif copy.exists():
                os.replace(copy, target)
