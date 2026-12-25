"""PCI-02A: the report keeps whether the inline policies of a role were read (D-11)."""
import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import ACCOUNT, SyntheticAccount, days_ago
from tests.contract.aws_errors import denied
from tests.contract.verdicts import verdict


RULES = ('iam-role-with-inline-policies', 'iam-inline-role-policy-allows-NotActions',
         'iam-inline-role-policy-allows-iam-PassRole', 'iam-inline-role-policy-allows-sts-AssumeRole')
TRUST = '{"Version": "2012-10-17", "Statement": []}'
ROLE = {'RoleName': 'plain', 'RoleId': 'AROASYNTHETIC0000PLAIN', 'Arn': f'arn:aws:iam::{ACCOUNT}:role/plain', 'Path': '/',
        'CreateDate': days_ago(400), 'AssumeRolePolicyDocument': TRUST}


@pytest.mark.parametrize('names, evidence, unknown', [({'PolicyNames': []}, 'evaluated', 0), (denied(), 'incomplete', 1)])
def test_a_role_without_inline_policies_is_clean_only_if_they_were_read(tmp_path, names, evidence, unknown):
    answers = {'iam:ListRoles': {'Roles': [ROLE]}, 'iam:GetRole': {'Role': ROLE}, 'iam:ListRolePolicies': names}
    results = scanner.scan_aws(SyntheticAccount(answers), ('iam',), tmp_path).results()
    for rule in RULES:
        found = verdict(results, rule)
        assert (found.evidence, len(found.flagged), len(found.unknown)) == (evidence, 0, unknown), rule
