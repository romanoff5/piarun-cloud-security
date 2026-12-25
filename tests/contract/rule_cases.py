"""Compare what a report says about one rule with what the AWS documentation lets a reviewer expect.

A case names every resource of the bad account that breaks the rule. All others, the careful account, and the inventory of
the bad account that is not named, must stay clean. Expectations are written from the requirement and the documentation.
"""
import collections

from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied
from tests.contract.verdicts import chosen, verdict


# file: the rule file. level: today's level, which must not become lower. insecure: every resource that breaks the rule.
# missed: those of them that the product does not flag. differs: their ID in docs/pci/PCI-02/DISAGREEMENTS.md.
Case = collections.namedtuple('Case', 'file rule level insecure source missed differs', defaults=(frozenset(), ''))
LEVELS = ('review', 'warning', 'danger')


class RefusingAccount(SyntheticAccount):
    """Refuses every request to the given services, and lets the caller ask who they are."""

    def __init__(self, services):
        super().__init__()
        self.refused = set(services)

    def answer(self, model, operation, parameters):
        if model.service_name in self.refused and operation != 'DescribeRegions':
            raise denied()
        return super().answer(model, operation, parameters)


def problems_in_bad_account(results, case):
    found = verdict(results, case.rule)
    named, others = chosen(found.flagged, case.insecure)
    expected = set(case.insecure) - set(case.missed)
    checks = (((found.status == 'flagged') == bool(expected), f'status is {found.status}'),
              (expected <= named, f'not flagged: {sorted(expected - named)}'),
              (not named & set(case.missed), f'the product agrees now; close {case.differs} and remove the mark'),
              (not others, f'{others} more items flagged: {[sorted(names) for names in found.flagged][:5]}'),
              (not found.unknown, f'{len(found.unknown)} items unknown'),
              (LEVELS.index(found.level) >= LEVELS.index(case.level), f'level is {found.level}'))
    return [text for passed, text in checks if not passed]


def problems_in_good_account(results, case):
    found = verdict(results, case.rule)
    checks = ((not found.flagged, f'flagged: {[sorted(names) for names in found.flagged][:5]}'),
              (not found.unknown, f'{len(found.unknown)} items unknown'),
              (found.evidence == 'evaluated', f'evidence is {found.evidence}'))
    return [text for passed, text in checks if not passed]


def problems_without_access(results, case):
    found = verdict(results, case.rule)
    return [] if not found.flagged and found.status == 'incomplete' else [f'{found.status} without any data']
