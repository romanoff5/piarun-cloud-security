"""The evidence of AWS rules is the same as before the walk through the resources moved (ticket 96), with both engines."""
import json

import pytest

from tests.engine_comparison.accounts import SCANS
from tests.evidence_record import OUTCOMES, RECORD, of_account, of_rule, rules_with_evidence, summary_of


BEFORE = json.loads(RECORD.read_text(encoding='utf-8'))
WHY = 'See tests/evidence_record.py for the way to compare'


def test_everything_has_recorded_values():
    assert list(BEFORE['rules']) == list(rules_with_evidence()) and list(BEFORE['accounts']) == list(SCANS['aws'])
    for part in (BEFORE['rules'], *BEFORE['accounts'].values()):
        assert all(len(values) == 1 + len(OUTCOMES) for values in part.values())


def test_the_recorded_evidence_has_every_outcome():
    """Evidence that decides nothing would be the same before and after whatever happens."""
    for part in (BEFORE['rules'], {name: values for name, values in BEFORE['accounts']['network-bad'].items()}):
        assert min(sum(values[position] for values in part.values()) for position in range(1, 5)) > 25


def test_each_rule_with_made_up_data():
    found = {name: summary_of(of_rule(name)) for name in rules_with_evidence()}
    assert {name for name in found if found[name] != BEFORE['rules'][name]} == set(), WHY


@pytest.mark.parametrize('account', SCANS['aws'])
def test_a_synthetic_account(account):
    before, found = BEFORE['accounts'][account], {name: summary_of(texts) for name, texts in of_account(account).items()}
    assert {name for name in {**before, **found} if before.get(name) != found.get(name)} == set(), WHY
