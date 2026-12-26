"""A results file with what a later step needs to name it: the digest of its bytes, and fields that the model leaves out."""
from __future__ import annotations

from collections.abc import Mapping
import dataclasses
import hashlib
from pathlib import Path
from typing import Any

from piarun.contracts.checks import SchemaError, number, optional, typed
from piarun.contracts.files import check_size
from piarun.contracts.javascript import javascript_payload
from piarun.contracts.json_text import Limits
from piarun.contracts.schema_1 import from_schema_1
from piarun.contracts.sqlite import sqlite_payload
from piarun.model import Finding, Results


SQLITE_START = b'SQLite format 3\0'
FOR_A_PERSON = 'review'  # The status of a finding that a person has to judge.


@dataclasses.dataclass(frozen=True, slots=True)
class Judged:
    """What the file says about a finding beside the model.

    mappings: the controls of benchmarks that the rule names. for_review: the file leaves the judgement to a person.
    """

    mappings: tuple[str, ...] = ()
    for_review: bool = False


@dataclasses.dataclass(frozen=True, slots=True)
class SavedFile:
    """Results of one file. digest: SHA-256 of its bytes, in lower case."""

    results: Results
    digest: str
    judged: Mapping[tuple[str, str], Judged]

    def about(self, finding: Finding) -> Judged:
        return self.judged[finding.service, finding.rule_id]


def _entries(data: dict[str, Any], name: str, fields: tuple[str, ...], where: str) -> list[tuple[str, ...]]:
    """The texts of these fields for each entry of a list. A missing one is left out."""
    found = []
    for position, entry in enumerate(optional(data, name, list, where) or []):
        place = f'{where}.{name}[{position}]'
        typed(entry, dict, place)
        found.append(tuple(text for field in fields if (text := optional(entry, field, str, place))))
    return [texts for texts in found if texts]


def _judged(data: dict[str, Any], where: str) -> Judged:
    """A mapping names a control that the rule gives evidence for. It proves no compliance, so "candidate" stays."""
    named = _entries(data, 'compliance', ('name', 'version', 'reference'), where)
    candidates = _entries(data, 'standard_mappings', ('benchmark_id', 'benchmark_version', 'control_id', 'coverage'), where)
    return Judged(tuple(dict.fromkeys(' '.join(texts) for texts in named + candidates)),
                  data.get('assessment_status') == FOR_A_PERSON)


def _check_unknown(finding: Finding, data: dict[str, Any], where: str) -> None:
    """Every unknown item has to be named. Otherwise it would look like a secure one."""
    summary = optional(data, 'evaluation_summary', dict, where) or {}
    counts = optional(summary, 'counts', dict, f'{where}.evaluation_summary') or {}
    if number(counts, 'unknown', f'{where}.evaluation_summary.counts') > finding.numbers.unknown:
        raise SchemaError(f'{where}.evaluation_summary.counts.unknown', 'more than the unknown items that are named')


def read_saved_file(path: Path, limits: Limits = Limits()) -> SavedFile:
    """Read a .js or .db file once, so that digest and results belong to the same bytes. Raises SchemaError and OSError."""
    if not path.is_file():
        raise SchemaError(path.name, 'is not a file')
    check_size(path, limits)
    content = path.read_bytes()
    read = sqlite_payload if content.startswith(SQLITE_START) else javascript_payload
    payload = read(content, path.name, limits)
    results = from_schema_1(payload, limits).results
    judged = {}
    for finding in results.findings:
        data = payload['services'][finding.service]['findings'][finding.rule_id]
        where = f'services.{finding.service}.findings.{finding.rule_id}'
        _check_unknown(finding, data, where)
        judged[finding.service, finding.rule_id] = _judged(data, where)
    return SavedFile(results, hashlib.sha256(content).hexdigest(), judged)
