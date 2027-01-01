"""Applies rules to the evidence of one scope, whether it was collected now or read from a saved report."""

from collections.abc import Iterable
from dataclasses import dataclass, replace

from piarun.engine import AssessmentEngine
from piarun.model import Inventory, Place, Results, Run
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.rules import Rule
from piarun.scan.azure.catalogue import undeclared_evidence
from piarun.scan.azure.profile_objects import NamedObject, missing_objects


@dataclass(frozen=True, slots=True)
class Decider:
    """objects: those that a rule profile names."""

    run: Run
    rules: tuple[Rule, ...]
    catalog: CollectorCatalog
    objects: tuple[NamedObject, ...] = ()

    def decide(self, scope: Place, services: Iterable[str], collected: Inventory, limited: bool) -> Results:
        """limited: the scope has services or Regions that were left out."""
        services = frozenset(services)
        rules = [rule for rule in self.rules if rule.service in services]
        inventory = replace(collected, gaps=(
            *collected.gaps, *undeclared_evidence(scope, rules, self.catalog),
            *missing_objects(scope, services, collected, self.objects)))
        findings = AssessmentEngine().evaluate(scope, inventory, rules)
        return Results(scope, self.run, tuple(services), inventory, findings, limited)
