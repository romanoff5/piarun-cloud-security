"""The contract of an engine. tests/contract/engine_suite.py checks it."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from piarun.model import Finding, Inventory, Place
from piarun.rules import Rule


class Engine(Protocol):
    def evaluate(self, account: Place, inventory: Inventory, rules: Sequence[Rule]) -> tuple[Finding, ...]:
        """One finding for each rule, ordered by service and rule ID.

        - The same input gives the same output. The order of rules and resources has no meaning.
        - Every finding names the gaps of its service, and those that its rule gives, so that it cannot look clean.
        - A rule decides once about its service if it has no kinds, or if SERVICE is one of them.
        - An error in a rule is an unknown item for that subject, and ends neither this rule nor another. Its evidence names
          the kind of error and not its message, which can contain sensitive values.
        - Every item is listed. Unlisted is for saved reports only.
        """
