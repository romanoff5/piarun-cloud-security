"""Files of results: a size limit for reading, and writing that leaves the earlier file or the complete new one."""
from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
import tempfile

from piarun.contracts.checks import SchemaError
from piarun.contracts.json_text import Limits


def check_size(path: Path, limits: Limits) -> None:
    if path.stat().st_size > limits.size:
        raise SchemaError(path.name, f'larger than {limits.size} bytes')


def replace_file(path: Path, write: Callable[[Path], None]) -> None:
    """write() fills a new file beside the target, which then takes its place."""
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix='.tmp')
    os.close(handle)
    try:
        write(Path(name))
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
