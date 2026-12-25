"""Read-only configuration of OpenSearch Service domains (Elasticsearch versions included)."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList

# DescribeDomains accepts five names in one request.
BATCH = 5


class OpenSearchFacade(ListingFacade):
    SCOPE = 'opensearch'

    async def get_domains(self, region):
        """Every domain of the Region. One that could not be described has only its name."""
        client = AWSFacadeUtils.get_client('opensearch', self.session, region)
        names = [row['DomainName'] for row in await self._pages(client, region, 'list_domain_names', 'DomainNames')]
        domains = []
        for start in range(0, len(names), BATCH):
            batch = names[start:start + BATCH]
            response = await self._read(client, region, 'describe_domains', DomainNames=batch)
            found = (response or {}).get('DomainStatusList') or []
            if response is not None and len(found) < len(batch):
                AWSFacadeUtils.record_incomplete(self.SCOPE, IncompleteList(), 'DescribeDomains', region=region)
            described = {row['DomainName'] for row in found}
            domains += found + [{'DomainName': name} for name in batch if name not in described]
        return domains
