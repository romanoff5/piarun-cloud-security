"""Only a domain has a status of its DKIM records (X-91): rule and proof, for new reports and for those saved earlier."""
import json
from types import SimpleNamespace

import pytest

from ScoutSuite.bridge.rulesets import Ruleset
from tests.rule_runs import run_rules

RULE = 'ses-identity-dkim-not-verified'
DOMAIN, ADDRESS = 'example.com', 'alerts@example.com'
WAITING = ('Pending', 'Failed', 'TemporaryFailure', 'NotStarted')
# (name, signing, status), the answer
CASES = [
    *[((DOMAIN, True, status), 'insecure') for status in WAITING], ((DOMAIN, True, 'Success'), 'secure'),
    ((DOMAIN, False, 'NotStarted'), 'secure'), ((DOMAIN, True, None), 'unknown'), ((DOMAIN, None, None), 'unknown'),
    *[((ADDRESS, signing, status), 'not_applicable') for signing in (True, False) for status in (*WAITING, 'Success', None)]]


def judged(tmp_path, identity):
    path = tmp_path / 'one.json'
    path.write_text(json.dumps({'rules': {f'{RULE}.json': [{'enabled': True, 'level': 'warning'}]}}))
    report = SimpleNamespace(service_list=['ses'], services={
        'ses': {'regions': {'eu-central-1': {'identities': {'one': identity}}}}})
    run_rules(Ruleset('aws', str(path)), report)
    return report.services['ses']['findings'][RULE]


@pytest.mark.parametrize('observed, answer', CASES)
@pytest.mark.parametrize('saved_earlier', [False, True], ids=['new', 'saved earlier'])
def test_only_a_domain_is_judged(tmp_path, observed, answer, saved_earlier):
    identity = dict(zip(('name', 'DkimEnabled', 'DkimVerificationStatus'), observed))
    if not saved_earlier:
        identity['IdentityType'] = 'EmailAddress' if identity['name'] == ADDRESS else 'Domain'
    finding = judged(tmp_path, identity)
    assert finding['flagged_items'] == (answer == 'insecure')
    assert (finding.get('assessment_status') == 'incomplete') == (answer == 'unknown')
    counts = finding['evaluation_summary']['counts']
    if saved_earlier and answer in ('secure', 'unknown'):  # Its proof does not know the type, and never claims a clean domain.
        answer = 'not_applicable'
    assert {kind for kind, number in counts.items() if number} == {answer}
