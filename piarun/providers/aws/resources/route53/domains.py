"""The domains that the account has registered."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class Domains(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.route53.get_domains(self.region), self._parse_domain)

    def _parse_domain(self, raw_domain):
        key = get_non_provider_id(raw_domain['DomainName'])
        return key, {
            'id': key,
            **picked(raw_domain, name='DomainName', auto_renew='AutoRenew', transfer_lock='TransferLock', expiry='Expiry'),
            'arn': self._arn('route53', self.facade.owner_id, 'domain', key)}
