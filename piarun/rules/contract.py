"""The contract of a rule. tests/contract/rule_suite.py checks it."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from piarun.model import CheckedItem, Inventory, Level, Place, Resource, RuleText


class Rule(Protocol):
    """Decides about resources of one service. It sees collected resources and gaps, and nothing else."""

    @property
    def id(self) -> str:
        """Stable, because reports, exceptions and scripts of users name it."""

    @property
    def service(self) -> str:
        """The service that the finding belongs to."""

    @property
    def level(self) -> Level: ...

    @property
    def kinds(self) -> tuple[str, ...]:
        """Kinds of resources it decides about. Empty: it decides once, about the service in this account."""

    @property
    def text(self) -> RuleText: ...

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterable[CheckedItem]:
        """The outcome for the subject, or for each setting in it that the rule looks at.

        - A value that is missing or has the wrong type is unknown, unless the rule asks whether it is absent.
        - If the decision needs other resources, a gap in the inventory that can hide them makes it unknown.
        - Every item has evidence and belongs to the subject. The same input gives the same items.
        """
