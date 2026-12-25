"""The finished data of one scan."""
from __future__ import annotations

import dataclasses

from piarun.model.finding import Finding, FindingStatus
from piarun.model.inventory import Inventory
from piarun.model.place import Place


@dataclasses.dataclass(frozen=True, slots=True)
class Run:
    """When and with what was scanned. time: as it was written, because reports exist in several notations."""

    time: str
    version: str
    ruleset: str


@dataclasses.dataclass(frozen=True, slots=True)
class Results:
    """An account, the services that were assessed, what was collected and what was found.

    limited: the scan left out services of the account, or a saved report calls itself incomplete without a reason.
    A finding with nothing flagged is incomplete if its service has gaps. Otherwise it would claim more than was read.
    """

    account: Place
    run: Run
    services: tuple[str, ...] = ()
    inventory: Inventory = Inventory()
    findings: tuple[Finding, ...] = ()
    limited: bool = False

    def __post_init__(self) -> None:
        if self.account.service is not None:
            raise ValueError('Results belong to a whole account')
        findings = tuple(sorted(self.findings, key=lambda finding: (finding.service, finding.rule_id)))
        names = {(finding.service, finding.rule_id) for finding in findings}
        if len(names) != len(findings):
            raise ValueError('Two findings of one rule')
        honest = (FindingStatus.FLAGGED, FindingStatus.INCOMPLETE)
        for finding in findings:
            if finding.status not in honest and self.inventory.gaps_of(finding.service):
                raise ValueError(f'{finding.rule_id}: {finding.status.value}, although data of {finding.service} is missing')
        object.__setattr__(self, 'findings', findings)
        object.__setattr__(self, 'services', tuple(sorted(set(self.services))))

    @property
    def is_complete(self) -> bool:
        """The whole account was read: nothing left out, no gap, and no finding that lacks data."""
        return not self.limited and self.inventory.is_complete and not any(finding.lacks_data for finding in self.findings)
