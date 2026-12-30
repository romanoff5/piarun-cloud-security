"""An isolated CLI handoff for explicit configuration. No scanner entry point is registered."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path
import sys

from piarun.providers.kubernetes.auth import ClusterTarget, SessionError
from piarun.providers.kubernetes.session import open_session


_LIMIT = 1024 * 1024
_INITIALIZATION_FAILED = 102


def parser() -> argparse.ArgumentParser:
    command = argparse.ArgumentParser(prog='scout kubernetes', allow_abbrev=False)
    command.add_argument('--config-file', required=True)
    command.add_argument('--context', required=True)
    command.add_argument('--do-not-persist-config', action='store_true')
    return command


def _read_config(path: Path) -> bytes:
    try:
        if path.drive.startswith('\\\\') or path.is_symlink() or not path.is_file():
            raise SessionError('invalid_kubeconfig')
        with path.open('rb') as config:
            content = config.read(_LIMIT + 1)
    except OSError:
        content = b''
    if not 0 < len(content) <= _LIMIT:
        raise SessionError('invalid_kubeconfig')
    return content


async def handoff(arguments: Sequence[str], target: ClusterTarget, diagnostic: Callable[[str], None] | None = None) -> int:
    """Test the CLI-to-session boundary without initiating assessment or writing kubeconfig."""
    options = parser().parse_args(arguments)
    emit = diagnostic if diagnostic is not None else lambda message: print(message, file=sys.stderr)
    if options.context != target.context:
        emit('Select the approved kubeconfig context.')
        return _INITIALIZATION_FAILED
    try:
        async with open_session(target, _read_config(Path(options.config_file))):
            return 0
    except SessionError as error:
        emit(str(error))
        return _INITIALIZATION_FAILED
