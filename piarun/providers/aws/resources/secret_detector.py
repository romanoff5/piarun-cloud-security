"""How collectors find secrets in texts and variables that they must not show."""
from collections.abc import Callable, Iterable
from typing import NamedTuple


class SecretDetector(NamedTuple):
    """Finds secrets. Its detections are masked (type, place, preview) and never hold the values."""

    version: str
    find: Callable[[str], list]  # In a text with lines.
    find_in_variables: Callable[[Iterable[tuple]], list]  # In pairs of name and value.
    summary: Callable[[object], str]  # What the report shows in place of a value.
