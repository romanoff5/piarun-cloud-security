"""S3. The names are those of tests/contract/accounts/s3.py."""
from tests.contract.accounts import s3 as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('s3', 's3control')
GUIDE = 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/'
ACLS, POLICIES = GUIDE + 'acl-overview.html', GUIDE + 'access-control-block-public-access.html'
LEVELS = {('AllUsers', 'read'): 'warning', ('AllUsers', 'read_acp'): 'warning', ('AuthenticatedUsers', 'read_acp'): 'warning'}


def public_acl(group, short, permission):
    """FULL_CONTROL includes every permission."""
    names = {f'{short}-{permission}'} | ({'everyone-full'} if short == 'everyone' else set())
    level = LEVELS.get((group, permission), 'danger')
    return Case('s3-bucket-world-acl', f's3-bucket-{group}-{permission}', level, names, ACLS)


def public_action(title, names, **more):
    return Case('s3-bucket-world-policy-arg', f's3-bucket-world-{title}-policy', 'danger', names, POLICIES, **more)


CASES = [
    Case('s3-bucket-allowing-cleartext', 's3-bucket-allowing-cleartext', 'warning', {'cleartext'},
         GUIDE + 'security-best-practices.html'),
    Case('s3-bucket-no-default-encryption', 's3-bucket-no-default-encryption', 'warning', set(),
         GUIDE + 'default-encryption-faq.html'),
    Case('s3-bucket-no-logging', 's3-bucket-no-logging', 'warning', {'nologs'}, GUIDE + 'ServerLogs.html'),
    Case('s3-bucket-no-mfa-delete', 's3-bucket-no-mfa-delete', 'warning', {'nomfa', 'noversions'},
         GUIDE + 'MultiFactorAuthenticationDelete.html'),
    Case('s3-bucket-no-versioning', 's3-bucket-no-versioning', 'warning', {'noversions'}, GUIDE + 'Versioning.html'),
    *[public_acl(group, short, permission) for group, short in (('AllUsers', 'everyone'), ('AuthenticatedUsers', 'accounts'))
      for permission in ('read', 'read_acp', 'write', 'write_acp')],
    public_action('Get', {'world-get', 'world-get-tls'}, missed={'world-get-tls'}, differs='X-12'),
    public_action('List', {'world-list'}), public_action('Put', {'world-put'}), public_action('Delete', {'world-delete'}),
    Case('s3-bucket-world-policy-star', 's3-bucket-world-policy-star', 'danger', {'world-star', 'world-anything'}, POLICIES,
         excess={'from-endpoint'}, differs='X-11'),
]
