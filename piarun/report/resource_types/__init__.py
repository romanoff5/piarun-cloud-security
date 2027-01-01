"""The declarations of resource pages: data, one JSON file for each service in the folder of its provider.

A declaration says which fields of a resource type a page shows, under which label and in which form. It has no code. The
viewer knows a closed list of forms, see js/declarations.js.
"""
from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import Any


SOURCE = Path(__file__).parent
Declarations = dict[str, dict[str, Any]]


def read_declarations(source: Path = SOURCE) -> dict[str, Declarations]:
    """{code of the provider: {path of the resource type: declaration}}. Raises ValueError if two files have the same type."""
    found: dict[str, Declarations] = {}
    for file in sorted(source.glob('*/*.json')):
        known = found.setdefault(file.parent.name, {})
        declared = json.loads(file.read_text(encoding='utf-8'))
        if twice := known.keys() & declared.keys():
            raise ValueError(f'{file.name} declares {", ".join(sorted(twice))} again')
        known.update(declared)
    return found


@functools.cache  # The files belong to the package and do not change while it runs.
def script() -> bytes:
    """All declarations as one file of the report: a browser loads no JSON from file://."""
    content = json.dumps(read_declarations(), ensure_ascii=True, separators=(',', ':'))
    return f"'use strict'\nglobalThis.Piarun ??= {{}}\nPiarun.resourceTypes = {content}\n".encode('ascii')
