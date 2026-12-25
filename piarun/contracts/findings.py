"""One finding of schema 1 to the model, and back."""
from __future__ import annotations

from typing import Any

from piarun.contracts.checks import FINDING, OBSERVATION, SchemaError, number, one_of, optional, required, texts
from piarun.contracts.json_text import thaw
from piarun.contracts.paths import Locator, item_path, subject_path
from piarun.model import (
    CheckedItem, Evidence, Finding, FindingStatus, Gap, GapStatus, Inventory, Level, Outcome, RuleText, Unlisted)


INCOMPLETE = 'incomplete'
ASSESSMENT = (None, INCOMPLETE, 'not_applicable', 'review')
NOT_RECORDED = 'ReasonNotRecorded'  # Reason code of a gap that a report mentions only as "incomplete".
POLICY_UNKNOWN = 'report'


class _Reader:
    """The parts of one finding in a file."""

    def __init__(self, service: str, data: dict[str, Any], locator: Locator, where: str) -> None:
        self.service, self.data, self.locator, self.where = service, data, locator, where
        summary = optional(data, 'evaluation_summary', dict, where) or {}
        self.summary, self.inner = summary, f'{where}.evaluation_summary'
        self.observed = self._observations()

    def _observations(self) -> dict[str, tuple[Outcome, Evidence]]:
        found = {}
        for place, row in enumerate(optional(self.summary, 'observations', list, self.inner) or []):
            where = f'{self.inner}.observations[{place}]'
            required(row, OBSERVATION, where)
            values = optional(row, 'observed_attributes', dict, where) or {}
            evidence = Evidence(values, optional(row, 'evidence_policy', str, where) or POLICY_UNKNOWN)
            found[row['resource_path']] = one_of(row['outcome'], Outcome, f'{where}.outcome'), evidence
        return found

    def _evidence(self, path: str) -> Evidence | None:
        """An observation describes an object, and an item often one setting of it."""
        end = len(path)
        while end > 0:
            if path[:end] in self.observed:
                return self.observed[path[:end]][1]
            end = path.rfind('.', 0, end)
        return None

    def _item(self, path: str, outcome: Outcome, field: str, key: str = '') -> CheckedItem:
        subject, setting = self.locator.locate(self.service, path, field)
        return CheckedItem(subject, outcome, self._evidence(path), setting, key)

    def items(self, name: str) -> list[CheckedItem]:
        paths = texts(self.data, name, self.where)
        keys = texts(self.data, 'item_keys', self.where) if name == 'items' else []
        if keys and len(keys) != len(paths):
            raise SchemaError(f'{self.where}.item_keys', 'not one key for each item')
        keys = keys or [''] * len(paths)
        return [self._item(path, Outcome.INSECURE, f'{self.where}.{name}[{place}]', keys[place])
                for place, path in enumerate(paths)]

    def unknown(self) -> list[CheckedItem]:
        paths = dict.fromkeys(path for path, (outcome, _) in self.observed.items() if outcome is Outcome.UNKNOWN)
        paths.update(dict.fromkeys(texts(self.data, 'undetermined_items', self.where)))
        return [self._item(path, Outcome.UNKNOWN, f'{self.where}: unknown item') for path in paths]

    def unlisted(self, listed: int, status: str | None) -> Unlisted:
        """What the report only counts. "Not flagged" is secure, except what the report calls not applicable.

        Evidence counts objects and checked_items counts evaluations, so the two sums can differ.
        """
        counts, where = optional(self.summary, 'counts', dict, self.inner) or {}, f'{self.inner}.counts'
        rest = max(0, number(self.data, 'checked_items', self.where) - listed)
        secure, nothing = number(counts, 'secure', where), number(counts, 'not_applicable', where)
        nothing = rest if status == 'not_applicable' else min(nothing, max(0, rest - secure))
        return Unlisted(rest - nothing, nothing)

    def text(self) -> RuleText:
        parts = {name: optional(self.data, name, str, self.where) or '' for name in ('rationale', 'remediation')}
        return RuleText(self.data['description'], references=tuple(texts(self.data, 'references', self.where)), **parts)

    def gaps(self, inventory: Inventory, incomplete: bool, unknown: bool) -> tuple[Gap, ...]:
        """The gaps that limit this finding. A flagged one can be complete although its service is not."""
        if not incomplete:
            return ()
        placeholder = Gap(self.locator.place(self.service, None), GapStatus.PARTIAL, NOT_RECORDED)
        return inventory.gaps_of(self.service) or (() if unknown else (placeholder,))


def read_finding(service: str, rule: str, data: Any, locator: Locator, inventory: Inventory) -> Finding:
    where = f'services.{service}.findings.{rule}'
    required(data, FINDING, where)
    status = optional(data, 'assessment_status', str, where)
    if status not in ASSESSMENT:
        raise SchemaError(f'{where}.assessment_status', 'unknown value')
    reader = _Reader(service, data, locator, where)
    flagged, excepted, unknown = reader.items('items'), reader.items('excepted_items'), reader.unknown()
    if number(data, 'flagged_items', where) != len(flagged):
        raise SchemaError(f'{where}.flagged_items', 'not the number of items')
    # Without a flagged item, a gap of the service prevents every other status, whatever the file says.
    incomplete = status == INCOMPLETE or not flagged and bool(inventory.gaps_of(service))
    return Finding(service, rule, one_of(data['level'], Level, f'{where}.level'), reader.text(), (*flagged, *unknown),
                   tuple(excepted), reader.gaps(inventory, incomplete, bool(unknown)),
                   reader.unlisted(len(flagged) + len(excepted) + len(unknown), status))


def _status(finding: Finding) -> str | None:
    if finding.lacks_data:
        return INCOMPLETE
    if finding.level is Level.REVIEW:
        return 'review'
    return 'not_applicable' if finding.status is FindingStatus.NOT_APPLICABLE else None


def _summary(finding: Finding) -> dict[str, Any] | None:
    """Evidence, and the outcomes that the other fields cannot tell apart.

    An observation is about the object of a flagged item. Secure items are only counted, as in every report of today.
    """
    rows = {}
    for item in finding.flagged + finding.excepted + finding.with_outcome(Outcome.UNKNOWN):
        if item.evidence:
            path = item_path(item) if item.outcome is Outcome.UNKNOWN else subject_path(item.resource)
            rows[path] = {'resource_path': path, 'outcome': item.outcome.value, 'evidence_policy': item.evidence.source,
                          'observed_attributes': thaw(item.evidence.values)}
    numbers = finding.numbers
    counts = {'insecure': numbers.flagged + numbers.excepted, 'unknown': numbers.unknown, 'secure': numbers.secure,
              'not_applicable': numbers.not_applicable}
    needed = rows or numbers.not_applicable
    return {'counts': counts, 'observations': [rows[path] for path in sorted(rows)]} if needed else None


def write_finding(finding: Finding) -> dict[str, Any]:
    flagged = sorted(finding.flagged, key=item_path)
    unknown = [item for item in finding.with_outcome(Outcome.UNKNOWN) if not item.evidence]
    always = {'description': finding.text.title, 'level': finding.level.value, 'checked_items': finding.numbers.checked,
              'items': [item_path(item) for item in flagged], 'flagged_items': len(flagged)}
    if_any = {'rationale': finding.text.rationale, 'remediation': finding.text.remediation,
              'references': list(finding.text.references), 'assessment_status': _status(finding),
              'excepted_items': sorted(map(item_path, finding.excepted)),
              'undetermined_items': sorted(map(item_path, unknown)),
              'item_keys': [item.key for item in flagged] if any(item.key for item in flagged) else None,
              'evaluation_summary': _summary(finding)}
    return {**always, **{name: value for name, value in if_any.items() if value}}
