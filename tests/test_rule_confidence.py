"""What a finding of each rule claims, and how sure it is, as it was before ticket 97 took the lists of names apart.

The recorded values describe that day. When a change is intended: python -B -m tests.test_rule_confidence, and name the reason.
"""
import itertools
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from ScoutSuite.core.finding_confidence import build_finding_confidence
from tests.default_output import digest


ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'tests/data/confidence.json'
RULES = sorted((ROOT / 'ScoutSuite/providers').glob('*/rules/findings/*.json'))
NUMBERS = [dict(zip(('secure', 'insecure', 'unknown', 'not_applicable'), numbers))
           for numbers in itertools.product((0, 2), (0, 1), (0, 1), (0, 3))]
# Every combination that the confidence of a finding depends on. None: the finding has no evidence.
FINDINGS = [{'flagged_items': flagged, 'assessment_status': status, 'evaluation_summary': counts and {'counts': counts}, **more}
            for flagged in (0, 1, 2) for status in (None, 'incomplete') for counts in (None, *NUMBERS)
            for more in ({}, {'finding_category': 'policy_dependent'},
                         {'finding_category': 'policy_dependent', 'severity_assigned': True})]


def claim_of(policy):
    return build_finding_confidence(SimpleNamespace(evidence_policy=policy), {})['claim_type']


def answers_of(policy):
    """One digest for the confidence of every possible finding of a policy."""
    rule = SimpleNamespace(evidence_policy=policy)
    return digest(json.dumps([build_finding_confidence(rule, finding) for finding in FINDINGS]))


def found():
    """{claim: rules}, and {policy: [claim, digest]}"""
    policies = {path: json.loads(path.read_text(encoding='utf-8')).get('evidence_policy') for path in RULES}
    rules = {}
    for path, policy in policies.items():
        rules.setdefault(claim_of(policy), []).append(f'{path.parts[-4]} {path.stem}')
    return {'rules': {claim: names if len(names) < 100 else len(names) for claim, names in rules.items()},
            'policies': {str(policy): [claim_of(policy), answers_of(policy)] for policy in
                         sorted({*policies.values(), 'identitycenter-admin-managed-policy-v1', 'no such policy'}, key=str)}}


@pytest.fixture(scope='module')
def before():
    return json.loads(RECORD.read_text(encoding='utf-8'))


def test_every_rule_claims_the_same_as_before(before):
    now = found()
    assert now['rules'] == before['rules'] and now['policies'].keys() == before['policies'].keys()
    assert {policy for policy, values in now['policies'].items() if values != before['policies'][policy]} == set()


def test_the_record_has_every_claim(before):
    assert len(before['rules']) == 8 and {claim for claim, _ in before['policies'].values()} == set(before['rules'])


if __name__ == '__main__':
    RECORD.write_text(json.dumps(found(), indent=1) + '\n', encoding='utf-8', newline='\n')
