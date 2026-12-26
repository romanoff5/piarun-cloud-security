"""The grants of a KMS key."""
from piarun.providers.aws import RegionResources, format_arn

UNCHANGED = (
    ('KeyId', 'key_id'), ('GrantId', 'grant_id'), ('Name', 'name'), ('CreationDate', 'create_date'),
    ('GranteePrincipal', 'grantee_principal'), ('RetiringPrincipal', 'retiring_principal'),
    ('IssuingAccount', 'issuing_account'), ('Operations', 'operations'), ('Constraints', 'constraints'))


def account_of(issuer):
    """The account in the ARN of the issuer, or None if it is not there."""
    if isinstance(issuer, str) and issuer.startswith('arn:'):
        account_parts = issuer.split(':', 5)
        account = account_parts[4] if len(account_parts) == 6 else None
    else:
        account = issuer if isinstance(issuer, str) else None
    if not isinstance(account, str) or not account.isdigit() or len(account) != 12:
        account = None
    return account


class Grants(RegionResources):
    def __init__(self, facade, region, key_id):
        super().__init__(facade, region)
        self.key_id = key_id

    async def fetch_all(self):
        raw_grants, status = await self.facade.kms.get_grants_with_status(self.region, self.key_id)
        if not isinstance(raw_grants, list):
            raw_grants, status = [], 'partial'
        for raw_grant in raw_grants:
            if (not isinstance(raw_grant, dict)
                    or not isinstance(raw_grant.get('GrantId'), str)
                    or not raw_grant['GrantId'] or raw_grant['GrantId'] in self):
                status = 'partial'
                continue
            ident, grant = self._parse_grant(raw_grant)
            self[ident] = grant
        census = getattr(self.facade.kms, 'grants_collection_status', None)
        if not isinstance(census, dict):
            census = {}
            self.facade.kms.grants_collection_status = census
        census[(self.region, self.key_id)] = status

    def _parse_grant(self, raw_grant):
        grant = {target: raw_grant.get(source) for source, target in UNCHANGED}
        account, resource = account_of(grant['issuing_account']), f'grant/{grant["grant_id"]}'
        grant['arn'] = format_arn(self.facade.partition, 'kms', self.region, account, resource) if account else None
        return grant['grant_id'], grant
