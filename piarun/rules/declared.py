"""Rules that a file declares, as objects that keep the contract of a rule."""
from __future__ import annotations

from collections.abc import Iterator, Mapping
import dataclasses
import datetime
from typing import Any

from piarun.model import (
    REGIONS, CheckedItem, Evidence, FrozenMap, Gap, GapStatus, Inventory, Level, Marker, Outcome, Place, Resource, RuleText)
from piarun.rules.answers import Answer, Truth, Undecided
from piarun.rules.conditions import Condition
from piarun.rules.contract import SERVICE
from piarun.rules.decisions import decide
from piarun.rules.items import Item, Names, Trail, below, fits, leads_somewhere, place_of, way_to
from piarun.rules.paths import ANY, Text


OUTCOMES = {Truth.MET: Outcome.INSECURE, Truth.NOT_MET: Outcome.SECURE, Truth.UNKNOWN: Outcome.UNKNOWN}
REASON = 'why unknown'  # Name of the reason beside the observed values. No path has a space.
PARTS_OF_ACCOUNT = (REGIONS, 'subscriptions', 'projects')
NO_OBJECT = Answer(Truth.UNKNOWN, 'a value where the path has an object')
NOT_COLLECTED, NOT_EVALUATED = 'RulePathNotCollected', 'RuleNotEvaluated'


def kinds_of(path: Names) -> tuple[str, ...]:
    """Kinds of resources that a path can lead through. Which of them are resources is known only when they are collected."""
    named = {name for name, following in zip(path[1:], path[2:]) if name != ANY and following}
    return (*sorted(named - ({REGIONS} if path[1:2] == (REGIONS,) else set())), SERVICE)


@dataclasses.dataclass(frozen=True, slots=True)
class DeclaredRule:
    """A rule file with the arguments of one entry of a ruleset.

    fields: the whole file with its arguments filled in, for reports. file, arguments: from the entry. doubt: why nothing is called secure, for example because
    the file has a field that nobody knows. now: the time of the scan.
    """

    id: str
    level: Level
    text: RuleText
    path: Names
    condition: Condition
    now: datetime.datetime
    suffix: Text | None = None
    fields: Mapping[str, Any] = FrozenMap()
    doubt: str = ''
    file: str = ''
    arguments: tuple[Any, ...] = ()

    @property
    def service(self) -> str:
        return self.path[0]

    @property
    def kinds(self) -> tuple[str, ...]:
        return kinds_of(self.path)

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[CheckedItem | Gap]:
        if isinstance(subject, Resource):
            names = subject.ref.names
            if fits(names, self.path):
                for found, trail in below(names, way_to(names, inventory), self.path):
                    yield self._judged(Item(subject.ref, found, trail, self.path, inventory))
            return
        root = inventory.tree.get(self.service)
        if root is None or not leads_somewhere(root, self.path[1:]) or self._without_parts(root):
            yield Gap(dataclasses.replace(subject, region=None), GapStatus.PARTIAL, NOT_COLLECTED)
        if root is None:
            return
        for found, trail in below((self.service,), (root,), self.path):
            yield self._judged(self._item_of_place(subject, found, trail, inventory))

    def _without_parts(self, root: Mapping[str, Any]) -> bool:
        """Every account has a Region, subscription or project. If there is none, nobody looked."""
        return any(self.path[1:3] == (part, ANY) and not root.get(part) for part in PARTS_OF_ACCOUNT)

    def _item_of_place(self, whole: Place, names: Names, trail: Trail, inventory: Inventory) -> Item:
        return Item(place_of(names, whole), names, trail, self.path, inventory)

    def _judged(self, item: Item) -> CheckedItem:
        """An error concerns this item only. Its message can contain an observed value, so only its kind is named."""
        try:
            answer = decide(self.condition, item, self.now) if item.is_reached else NO_OBJECT
            setting = self._marked(item) if answer.truth is Truth.MET else item.setting
        except Exception as error:
            answer, setting = Answer(Truth.UNKNOWN, type(error).__name__), item.setting
        if answer.truth is Truth.NOT_MET and self.doubt:
            answer = Answer(Truth.UNKNOWN, self.doubt)
        if not item.seen:
            item.seen[item.setting or '.'.join(item.names)] = Marker.PRESENT
        reason = {REASON: answer.why} if answer.truth is Truth.UNKNOWN else {}
        evidence = Evidence(FrozenMap({**item.seen, **reason}), '.'.join(self.path))
        return CheckedItem(item.owner, OUTCOMES[answer.truth], evidence, setting)

    def _marked(self, item: Item) -> str:
        """The item with the setting that a report marks."""
        if self.suffix is None:
            return item.setting
        try:
            suffix = self.suffix.filled(item.text_at)
        except Undecided:
            return item.setting
        return '.'.join(filter(None, (item.setting, suffix)))


@dataclasses.dataclass(frozen=True, slots=True)
class UnreadableRule:
    """A rule that was asked for and cannot be evaluated. Its finding is incomplete, so nobody takes it for passed."""

    id: str
    service: str
    level: Level
    text: RuleText
    kinds: tuple[str, ...] = ()

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[Gap]:
        if isinstance(subject, Place):
            yield Gap(dataclasses.replace(subject, region=None), GapStatus.FAILED, NOT_EVALUATED, self.id)
