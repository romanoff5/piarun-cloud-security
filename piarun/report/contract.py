"""The contract of a report. tests/contract/report_suite.py checks it."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from piarun.model import Results


class Report(Protocol):
    def write(self, results: Results, folder: Path) -> tuple[Path, ...]:
        """Write files into an existing folder and return their paths. It needs no provider and no network.

        - The same results give the same files.
        - Flagged items, unknown items and gaps are all in the files, with what identifies the resource.
        - A report that cannot be written raises OSError and leaves no file of its own.
        """
