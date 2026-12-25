"""Read-only configuration of OpenSearch Service domains (Elasticsearch versions included)."""
from ScoutSuite.core.console import print_exception
from ScoutSuite.providers.aws.facade.basefacade import AWSBaseFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, IncompleteList
from ScoutSuite.providers.utils import run_concurrently

# DescribeDomains accepts five names in one request.
BATCH = 5


class OpenSearchFacade(AWSBaseFacade):
    async def get_domains(self, region):
        """Every domain of the Region. One that could not be described has only its name."""
        client = AWSFacadeUtils.get_client('opensearch', self.session, region)
        if client is None:
            return IncompleteList()  # Recorded when the client could not be created.
        try:
            # This list has no pages.
            response = await run_concurrently(lambda: client.list_domain_names())
        except Exception as e:
            self._failed(e, 'ListDomainNames', region)
            return IncompleteList()
        names = [row['DomainName'] for row in response.get('DomainNames') or []]
        domains = []
        for start in range(0, len(names), BATCH):
            batch = names[start:start + BATCH]
            try:
                response = await run_concurrently(lambda batch=batch: client.describe_domains(DomainNames=batch))
                found = response.get('DomainStatusList') or []
            except Exception as e:
                self._failed(e, 'DescribeDomains', region)
                found = []
            else:
                if len(found) < len(batch):
                    AWSFacadeUtils.record_incomplete('opensearch', IncompleteList(), 'DescribeDomains', region=region)
            described = {row['DomainName'] for row in found}
            domains += found + [{'DomainName': name} for name in batch if name not in described]
        return domains

    @staticmethod
    def _failed(error, operation, region):
        AWSFacadeUtils.record_listing_failure('opensearch', error, operation, region=region)
        print_exception(f'Failed to read OpenSearch configuration ({operation}): {error}')
