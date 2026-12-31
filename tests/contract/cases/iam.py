"""IAM and KMS. The names are those of tests/contract/accounts/iam.py."""
from tests.contract.accounts import iam as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('iam', 'kms')
GUIDE = 'https://docs.aws.amazon.com/IAM/latest/UserGuide/'
PRACTICE, POLICIES = GUIDE + 'best-practices.html', GUIDE + 'reference_policies_elements_action.html'
NOT_ACTION, PASS_ROLE = GUIDE + 'reference_policies_elements_notaction.html', GUIDE + 'id_roles_use_passrole.html'
PASSWORDS, REPORT = GUIDE + 'id_credentials_passwords_account-policy.html', GUIDE + 'id_credentials_getting-report.html'
KEYS, ROOT = GUIDE + 'id_credentials_access-keys.html', GUIDE + 'root-user-best-practices.html'
REFERENCE = 'https://docs.aws.amazon.com/service-authorization/latest/reference/list_iam.html'
INLINE = GUIDE + 'access_policies_managed-vs-inline.html'
CONFUSED, PRINCIPAL = GUIDE + 'confused-deputy.html', GUIDE + 'reference_policies_elements_principal.html'

INLINE_USERS = {'userinline', 'usernot', 'userassume', 'userpass', 'useradmin'}
INLINE_GROUPS = {'groupinline', 'groupnot', 'groupassume', 'grouppass', 'groupadmin'}
INLINE_ROLES = {'roleinline', 'rolenot', 'roleassume', 'rolepass', 'roleadmin'}
OTHER_EMPTY = INLINE_GROUPS | {'nobody'}  # No user belongs to any of them.
ROOT_USER = {'<root_account>'}


def inline(kind, suffix, title, source):
    """Three rules of one file. "Everything except IAM" also allows assuming any role, but not passing one."""
    file = 'iam-inline-policy-allows-NotActions' if suffix == 'not' else 'iam-inline-policy-for-role'
    names = {kind + suffix} | ({kind + 'not'} if suffix == 'assume' else set())
    return Case(file, f'iam-inline-{kind}-policy-allows-{title}', 'danger', names, source)


CASES = [
    Case('iam-assume-role-lacks-external-id-and-mfa', 'iam-assume-role-lacks-external-id-and-mfa', 'danger',
         {'partner', 'anyone'}, CONFUSED),
    Case('iam-assume-role-policy-allows-all', 'iam-assume-role-policy-allows-all', 'danger', {'anyone'}, PRINCIPAL),
    Case('iam-ec2-role-without-instances', 'iam-ec2-role-without-instances', 'warning', {'idle'}, PRACTICE),
    Case('iam-group-with-inline-policies', 'iam-group-with-inline-policies', 'warning', INLINE_GROUPS, INLINE),
    Case('iam-group-with-no-users', 'iam-group-with-no-users', 'warning', OTHER_EMPTY, PRACTICE),
    *[inline(kind, suffix, title, source) for kind in ('user', 'group', 'role') for suffix, title, source in (
        ('not', 'NotActions', NOT_ACTION), ('assume', 'sts-AssumeRole', POLICIES), ('pass', 'iam-PassRole', PASS_ROLE))],
    Case('iam-lightspin-user-action-denied-for-group', 'iam-lightspin-user-action-denied-for-group', 'danger',
         {'uselessdeny'}, REFERENCE),
    Case('iam-managed-policy-allows-NotActions', 'iam-managed-policy-allows-NotActions', 'danger', {'allbut'}, NOT_ACTION),
    Case('iam-managed-policy-allows-full-privileges', 'iam-managed-policy-allows-full-privileges', 'danger', {'admin'},
         PRACTICE),
    Case('iam-managed-policy-for-role', 'iam-managed-policy-allows-sts-AssumeRole', 'danger', {'assumeany', 'allbut'},
         POLICIES),
    Case('iam-managed-policy-for-role', 'iam-managed-policy-allows-iam-PassRole', 'danger',
         {'passany', 'passpattern', 'passalone'}, PASS_ROLE),
    Case('iam-managed-policy-no-attachments', 'iam-managed-policy-no-attachments', 'warning', {'forgotten'},
         GUIDE + 'access_policies_manage-attach-detach.html'),
    Case('iam-no-support-role', 'iam-no-support-role', 'warning', {'support'},
         'https://docs.aws.amazon.com/securityhub/latest/userguide/iam-controls.html#iam-18'),
    Case('iam-password-policy-expiration-threshold', 'iam-password-policy-expiration-threshold', 'review',
         {'password_policy'}, PASSWORDS),
    Case('iam-password-policy-minimum-length', 'iam-password-policy-minimum-length', 'warning',
         {'password_policy'}, PASSWORDS),
    Case('iam-password-policy-no-expiration', 'iam-password-policy-no-expiration', 'review', {'password_policy'}, PASSWORDS),
    Case('iam-password-policy-reuse-enabled', 'iam-password-policy-reuse-enabled', 'warning', {'password_policy'}, PASSWORDS),
    Case('iam-role-with-inline-policies', 'iam-role-with-inline-policies', 'warning', INLINE_ROLES, INLINE),
    Case('iam-root-account-no-hardware-mfa', 'iam-root-account-no-hardware-mfa', 'danger', ROOT_USER, ROOT),
    Case('iam-root-account-no-mfa', 'iam-root-account-no-mfa', 'danger', ROOT_USER, ROOT),
    Case('iam-root-account-used-recently', 'iam-root-account-used-recently', 'warning', ROOT_USER, ROOT),
    Case('iam-root-account-with-active-certs', 'iam-root-account-with-active-certs', 'danger', ROOT_USER, REPORT),
    Case('iam-root-account-with-active-keys', 'iam-root-account-with-active-keys', 'danger', ROOT_USER, ROOT),
    Case('iam-unused-credentials-not-disabled', 'iam-unused-credentials-not-disabled', 'warning',
         {'nomfa', 'oldkey', 'both'}, REPORT),
    Case('iam-user-no-key-rotation', 'iam-user-no-Active-key-rotation', 'warning', {'oldkey'}, KEYS),
    Case('iam-user-no-key-rotation', 'iam-user-no-Inactive-key-rotation', 'warning', {'oldinactive'}, KEYS),
    Case('iam-user-with-multiple-access-keys', 'iam-user-with-multiple-access-keys', 'warning', {'twokeys'}, KEYS),
    Case('iam-user-with-password-and-key', 'iam-user-with-password-and-key', 'warning', {'both'}, PRACTICE),
    Case('iam-user-with-policies', 'iam-user-with-inline-policies', 'warning', INLINE_USERS, INLINE),
    Case('iam-user-without-mfa', 'iam-user-without-mfa', 'danger', {'nomfa'}, PRACTICE),
    Case('kms-cmk-rotation-disabled', 'kms-cmk-rotation-disabled', 'warning', {'fixed'},
         'https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html'),
]
# Rules of our own, which the original project does not have (X-113).
OWN_CASES = [
    Case('iam-inline-policy-allows-full-privileges', f'iam-inline-{kind}-policy-allows-full-privileges', 'danger',
         {kind + 'admin'}, PRACTICE) for kind in ('user', 'group', 'role')]
