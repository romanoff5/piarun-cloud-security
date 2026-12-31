"""The SES identities of a Region: domains and addresses that may send."""
from piarun.providers.aws import AWSCompositeResources, get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion
from piarun.providers.aws.resources.ses.identity_policies import IdentityPolicies

NOT_READ = {'DkimEnabled': None, 'DkimVerificationStatus': None, 'details_collection_status': 'failed'}


def _status(dkim, kind):
    """AWS documents the status only for domains, so an address without one is no gap."""
    return dkim['DkimVerificationStatus'] if kind == 'Domain' else dkim.get('DkimVerificationStatus')


class Identities(ListedInRegion, AWSCompositeResources):
    _children = [(IdentityPolicies, 'policies')]

    async def fetch_all(self):
        await self._keep(self.facade.ses.get_identities(self.region), self._parse_identity)
        await self._fetch_children_of_all_resources(resources=self, scopes={
            key: {'region': self.region, 'identity_name': identity['name']} for key, identity in self.items()})
        for identity in self.values():
            if identity.get('policies_inventory_status') == 'failed' and not identity['policies']:
                identity.update(policies=None, policies_count=None)  # Nobody knows whether there are any.

    def _parse_identity(self, raw_identity):
        name, dkim = raw_identity
        kind = 'EmailAddress' if '@' in name else 'Domain'  # The names of AWS for the two types.
        known = NOT_READ if dkim is None else {
            'DkimEnabled': dkim['DkimEnabled'], 'DkimVerificationStatus': _status(dkim, kind)}
        return get_non_provider_id(name), {
            'name': name, 'arn': self._arn('ses', self.facade.owner_id, 'identity', name), 'IdentityType': kind, **known}
