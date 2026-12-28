"""Who the access control list of a bucket lets in."""
from piarun.providers.aws import AWSFacadeUtils, run_concurrently
from piarun.providers.aws.facade.details import report_unless_gone
from piarun.providers.aws.facade.s3_catalog import S3CatalogFacade
from piarun.providers.aws.facade.s3_settings import GONE

GROUPS = 'http://acs.amazonaws.com/groups/'
GROUP_NAMES = {GROUPS + 'global/AuthenticatedUsers': 'Authenticated users', GROUPS + 'global/AllUsers': 'Everyone',
               GROUPS + 's3/LogDelivery': 'Log delivery'}
PERMISSIONS = {'read': 'READ', 'write': 'WRITE', 'read_acp': 'READ_ACP', 'write_acp': 'WRITE_ACP'}
UNKNOWN = 'Unknown'


def _described(grantee):
    """Key and entry of a grantee without any permission."""
    account, uri = grantee.get('ID'), grantee.get('URI')
    name = grantee.get('DisplayName') or account or GROUP_NAMES.get(uri, uri) or UNKNOWN
    entry = {'DisplayName': name, **({'URI': uri} if uri else {}), 'permissions': dict.fromkeys(PERMISSIONS, False)}
    return account or (uri or '').rpartition('/')[2] or UNKNOWN, entry


def grantees_of(grants: list) -> dict:
    """One entry for each grantee, with the permissions of all its grants together."""
    grantees = {}
    for grant in grants:
        key, entry = _described(grant['Grantee'])
        permissions, given = grantees.setdefault(key, entry)['permissions'], grant['Permission']
        for name, needed in PERMISSIONS.items():
            permissions[name] = permissions[name] or given in (needed, 'FULL_CONTROL')
    return grantees


class S3GrantsFacade(S3CatalogFacade):
    async def _get_and_set_s3_acls(self, bucket: dict):
        bucket.update(grantees={}, acl_collection_status='failed')
        client = AWSFacadeUtils.get_client('s3', self.session, bucket.get('region'))
        try:
            answer = await run_concurrently(lambda: client.get_bucket_acl(Bucket=bucket['Name']))
            bucket.update(grantees=grantees_of(answer['Grants']), acl_collection_status='success')
        except Exception as error:
            self._record_context_issue('BucketACL')  # Without it the empty field would look like a private bucket.
            report_unless_gone(f'the access control list of the bucket {bucket["Name"]}', error, *GONE)
