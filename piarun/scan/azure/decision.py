"""Applies rules to the evidence of one scope, whether it was collected now or read from a saved report."""

from collections.abc import Iterable
from dataclasses import dataclass, replace

from piarun.engine import AssessmentEngine
from piarun.model import Inventory, Place, Results, Run
from piarun.rules import Rule
from piarun.scan.azure.catalogue import undeclared_evidence


@dataclass(frozen=True, slots=True)
class Decider:
    """kinds: (service, kind) of what was read for the evidence."""

    run: Run
    rules: tuple[Rule, ...]
    kinds: frozenset[tuple[str, str]]

    def decide(self, scope: Place, services: Iterable[str], collected: Inventory, limited: bool) -> Results:
        """limited: the scope has services or Regions that were left out."""
        services = frozenset(services)
        rules = [rule for rule in self.rules if rule.service in services]
        inventory = replace(collected, gaps=(*collected.gaps, *undeclared_evidence(scope, rules, self.kinds)))
        findings = AssessmentEngine().evaluate(scope, inventory, rules)
        return Results(scope, self.run, tuple(services), inventory, findings, limited)
