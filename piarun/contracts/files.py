"""Files of results: a size limit for reading, and writing that leaves the earlier files or the complete new ones."""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
import contextlib
import os
from pathlib import Path
import shutil
import uuid

from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import Limits


Write = Callable[[Path], None]


def check_size(path: Path, limits: Limits) -> None:
    if path.stat().st_size > limits.size:
        raise SchemaError(path.name, f'larger than {limits.size} bytes')


def read_content(path: Path, limits: Limits) -> bytes:
    """All bytes of a file, so that every later step sees the same content."""
    if not path.exists():
        raise FileNotFoundError(f'{path} does not exist')
    if not path.is_file():
        raise SchemaError(path.name, 'is not a file')
    check_size(path, limits)
    return path.read_bytes()


def _beside(path: Path) -> Path:
    """A new name in the same folder, because only there one file can take the place of another in one step."""
    return path.with_name(f'{path.name}.{uuid.uuid4().hex}.tmp')


def _remove(paths: list[Path]) -> None:
    for path in paths:
        with contextlib.suppress(OSError):
            path.unlink(missing_ok=True)


def _flush(path: Path) -> None:
    """Wait until the disk has the content, so that it is complete even after a power failure."""
    with open(path, 'r+b') as written:
        os.fsync(written.fileno())


def _keep(path: Path, copy: Path) -> bool:
    """A second name for an earlier file, or a copy where the file system has only one name for each file."""
    if not path.exists():
        return False
    try:
        os.link(path, copy)
    except OSError:
        shutil.copy2(path, copy)
    return True


def _undo(done: list[tuple[Path, Path | None]]) -> None:
    for path, earlier in reversed(done):
        with contextlib.suppress(OSError):  # The error that led here is the one to report.
            path.unlink(missing_ok=True) if earlier is None else os.replace(earlier, path)


def replace_files(writers: Mapping[Path, Write], packaged: Collection[Path] = ()) -> None:
    """Each writer fills a new file beside its target. When all are complete, they take the places of the targets.

    After an error every target is as it was, and the error goes on to the caller. If the process is killed while the files
    change places, some are new and some are not, but each is complete.

    packaged: targets that are copies of files of this package. Nobody waits for the disk for them, because each wait can be long
    on a slow disk. After a power failure such a file may be empty until the next report is written; the others are complete.
    """
    prepared = {path: _beside(path) for path in writers}
    kept = {path: _beside(path) for path in writers}
    done: list[tuple[Path, Path | None]] = []
    try:
        for path, write in writers.items():
            write(prepared[path])
            if path not in packaged:
                _flush(prepared[path])
        for path, new in prepared.items():
            earlier = kept[path] if _keep(path, kept[path]) else None
            os.replace(new, path)
            done.append((path, earlier))
    except BaseException:
        _undo(done)
        raise
    finally:
        _remove([*prepared.values(), *kept.values()])


def replace_file(path: Path, write: Write) -> None:
    replace_files({path: write})
