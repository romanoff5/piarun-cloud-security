"""Break one API operation of a synthetic account, and find rules that then look better than they are."""
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied, error
from tests.contract.canonical import findings_of, status_of
from tests.contract.verdicts import names_on


FAULTS = {
    'denied': denied(),
    'throttled': error('ThrottlingException', 400),
    'broken': error('InternalFailure', 500),
}


class ReversedAccount(SyntheticAccount):
    """Lists its resources in the opposite order. AWS promises no order."""

    def answer(self, model, operation, parameters):
        answer = super().answer(model, operation, parameters)
        if not operation.startswith(('List', 'Describe')):
            return answer
        return {name: value[::-1] if isinstance(value, list) else value for name, value in answer.items()}


def with_fault(answers, operation, fault):
    return SyntheticAccount({**answers, operation: FAULTS[fault]})


def _named_items(results, finding):
    return {frozenset(names_on(results['services'], path)) for path in finding.get('items') or []}


def looks_better(before, after):
    """Rules that lost a flagged item, although the second report does not say that they lack data."""
    later = {rule: finding for _, rule, finding in findings_of(after)}
    for _, rule, finding in findings_of(before):
        if status_of(finding) != 'flagged' or later[rule].get('assessment_status') == 'incomplete':
            continue
        lost = _named_items(before, finding) - _named_items(after, later[rule])
        if lost:
            yield rule, status_of(later[rule]), len(lost)
