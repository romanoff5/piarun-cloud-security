"""PCI-02A: details that AWS refused are unknown. They are not an empty list, and do not cost the report (D-13)."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.accounts import iam, trails
from tests.contract.faults import with_fault
from tests.contract.verdicts import verdict


DETAILS = [
    (iam, 'iam:ListInstanceProfilesForRole', ['iam-ec2-role-without-instances']),
    (iam, 'iam:ListEntitiesForPolicy', ['iam-managed-policy-no-attachments', 'iam-no-support-role']),
    (trails, 'cloudtrail:GetTrailStatus', ['cloudtrail-no-cloudwatch-integration', 'cloudtrail-partial-data-logging',
                                           'cloudtrail-no-logging']),
]


@pytest.mark.parametrize('fault', ['denied', 'throttled'])
@pytest.mark.parametrize('module, operation, rules', DETAILS, ids=[operation for _, operation, _ in DETAILS])
def test_a_refused_detail_is_unknown(tmp_path, module, operation, rules, fault):
    account = with_fault(module.good(), operation, fault)
    run = scanner.scan_aws(account, module.SERVICES, tmp_path, **getattr(module, 'OPTIONS', {}))
    assert run.exit_code == 200
    for rule in rules:
        found = verdict(run.results(), rule)
        assert (found.status, found.flagged) == ('incomplete', []), rule
