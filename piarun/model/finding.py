"""What a rule found. Status and numbers follow from items and gaps; nothing can set them (docs/adr/0003)."""
from __future__ import annotations

from collections.abc import Mapping
import dataclasses
import enum
from typing import Any, NamedTuple

from piarun.model.inventory import Gap
from piarun.model.place import Place, ResourceRef
from piarun.model.values import freeze


class Level(enum.Enum):
    DANGER = 'danger'
    WARNING = 'warning'
    REVIEW = 'review'


class Outcome(enum.Enum):
    SECURE = 'secure'
    INSECURE = 'insecure'
    UNKNOWN = 'unknown'
    NOT_APPLICABLE = 'not_applicable'


class FindingStatus(enum.Enum):
    FLAGGED = 'flagged'                # At least one flagged item. Others may still be unknown, see Finding.lacks_data.
    INCOMPLETE = 'incomplete'          # Nothing flagged, and data is missing.
    REVIEW = 'review'                  # Nothing flagged by a rule whose result a person has to judge.
    EXCEPTED = 'excepted'              # Every insecure item was accepted. That does not make them secure.
    SECURE = 'secure'
    NOT_APPLICABLE = 'not_applicable'  # Nothing to check, and collection was complete.


@dataclasses.dataclass(frozen=True, slots=True)
class Evidence:
    """Observed values and where they came from. A value that was not in the answer is Marker.ABSENT, not left out."""

    values: Mapping[str, Any]
    source: str

    def __post_init__(self) -> None:
        object.__setattr__(self, 'values', freeze(self.values, 'evidence'))
        if not self.source:
            raise ValueError('Evidence needs a source')


@dataclasses.dataclass(frozen=True, slots=True)
class CheckedItem:
    """A resource, or a setting inside of it, and what the evidence says.

    resource: a Place if the setting belongs to the account or Region itself. setting: names joined by dots, or empty.
    key: names a list element by its content, because its position in the setting can change.
    """

    resource: ResourceRef | Place
    outcome: Outcome
    evidence: Evidence | None = None
    setting: str = ''
    key: str = ''

    def __post_init__(self) -> None:
        if self.outcome is Outcome.SECURE and not (self.evidence and self.evidence.values):
            raise ValueError('Nothing is secure without an observed value')

    @property
    def service(self) -> str | None:
        return self.resource.service if isinstance(self.resource, Place) else self.resource.place.service

    def sort_key(self) -> tuple[object, ...]:
        """The key at the end, because two elements can be at one position in two reports, but not in one."""
        ref = self.resource
        whole = (ref.sort_key(), (), '', '') if isinstance(ref, Place) else ref.sort_key()
        return whole, self.setting, self.outcome.value, self.key


@dataclasses.dataclass(frozen=True, slots=True)
class Unlisted:
    """Items that a saved report only counted. Insecure and unknown ones are always listed. An engine never uses this."""

    secure: int = 0
    not_applicable: int = 0

    def __post_init__(self) -> None:
        if min(self.secure, self.not_applicable) < 0:
            raise ValueError('A number of items is not negative')


@dataclasses.dataclass(frozen=True, slots=True)
class RuleText:
    """What a rule tells the reader."""

    title: str
    rationale: str = ''
    remediation: str = ''
    references: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, 'references', tuple(self.references))


class Numbers(NamedTuple):
    checked: int
    flagged: int
    excepted: int
    unknown: int
    secure: int
    not_applicable: int


@dataclasses.dataclass(frozen=True, slots=True)
class Finding:
    """The result of one rule. excepted: insecure items that the user accepted. gaps: what was missing in its data."""

    service: str
    rule_id: str
    level: Level
    text: RuleText
    items: tuple[CheckedItem, ...] = ()
    excepted: tuple[CheckedItem, ...] = ()
    gaps: tuple[Gap, ...] = ()
    unlisted: Unlisted = Unlisted()

    def __post_init__(self) -> None:
        for field in ('items', 'excepted', 'gaps'):
            object.__setattr__(self, field, tuple(sorted(getattr(self, field), key=lambda part: part.sort_key())))
        if any(item.outcome is not Outcome.INSECURE for item in self.excepted):
            raise ValueError(f'{self.rule_id}: only an insecure item can be excepted')
        if not all(gap.place.covers(self.service) for gap in self.gaps):
            raise ValueError(f'{self.rule_id}: a gap of another service')
        if any(item.service != self.service for item in self.items + self.excepted):
            raise ValueError(f'{self.rule_id}: an item of another service')

    def with_outcome(self, outcome: Outcome) -> tuple[CheckedItem, ...]:
        return tuple(item for item in self.items if item.outcome is outcome)

    @property
    def flagged(self) -> tuple[CheckedItem, ...]:
        return self.with_outcome(Outcome.INSECURE)

    @property
    def lacks_data(self) -> bool:
        return bool(self.gaps) or any(item.outcome is Outcome.UNKNOWN for item in self.items)

    @property
    def numbers(self) -> Numbers:
        count = {outcome: len(self.with_outcome(outcome)) for outcome in Outcome}
        parts = (count[Outcome.INSECURE], len(self.excepted), count[Outcome.UNKNOWN],
                 count[Outcome.SECURE] + self.unlisted.secure,
                 count[Outcome.NOT_APPLICABLE] + self.unlisted.not_applicable)
        return Numbers(sum(parts), *parts)

    @property
    def status(self) -> FindingStatus:
        in_order = ((bool(self.flagged), FindingStatus.FLAGGED), (self.lacks_data, FindingStatus.INCOMPLETE),
                    (self.level is Level.REVIEW, FindingStatus.REVIEW), (bool(self.excepted), FindingStatus.EXCEPTED),
                    (self.numbers.secure > 0, FindingStatus.SECURE))
        return next((status for applies, status in in_order if applies), FindingStatus.NOT_APPLICABLE)
