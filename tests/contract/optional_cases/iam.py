"""IAM. The names are those of tests/contract/accounts/optional_iam.py."""
from tests.contract.accounts import optional_iam as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('iam',)
GUIDE = 'https://docs.aws.amazon.com/IAM/latest/UserGuide/'
MFA, UNUSED = GUIDE + 'id_credentials_mfa_configure-api-require.html', GUIDE + 'best-practices.html'
PASSWORDS, ONLY_ROLES = GUIDE + 'id_credentials_passwords_account-policy.html', GUIDE + 'id_roles_use_permissions-to-switch.html'

CASES = [
    Case('iam-assume-role-no-mfa', 'iam-assume-role-no-mfa', 'danger', {'nomfa', 'mfafalse', 'onlyid'}, MFA),
    *[Case('iam-inline-policy-allows-non-sts-action', f'iam-inline-{kind}-policy-allows-non-sts-action', 'danger',
           {kind + 'reads'}, ONLY_ROLES) for kind in ('user', 'group', 'role')],
    Case('iam-managed-policy-allows-non-sts-action', 'iam-managed-policy-allows-non-sts-action', 'danger',
         {'reader', 'allbut'}, ONLY_ROLES),
    *[Case(f'iam-password-policy-no-{kind}-required', f'iam-password-policy-no-{kind}-required', 'danger',
           {'password_policy'}, PASSWORDS) for kind in ('lowercase', 'uppercase', 'number', 'symbol')],
    Case('iam-user-unused-access-key-initial-setup', 'iam-user-unused-access-key-initial-setup', 'warning', {'keyunused'}, UNUSED)]
