from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.utils import get_non_provider_id


def tls_status(policy):
    """weak, strong or unknown for the security policy of a custom domain name."""
    if policy == 'TLS_1_0':
        return 'weak'
    if str(policy).startswith(('TLS_1_2', 'SecurityPolicy_TLS12', 'SecurityPolicy_TLS13')):
        return 'strong'
    return 'unknown'


class Domains(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.apigateway.get_domain_names(self.region):
            key, domain = self._parse_domain(raw)
            self[key] = domain

    def _parse_domain(self, raw):
        key = get_non_provider_id(raw['domainName'] + str(raw.get('domainNameId') or ''))
        endpoint = raw.get('endpointConfiguration') or {}
        return key, {
            'id': key, 'name': raw['domainName'], 'region': self.region,
            'arn': raw.get('domainNameArn') or
            f"arn:{self.facade.partition}:apigateway:{self.region}::/domainnames/{raw['domainName']}",
            'status': raw.get('domainNameStatus'),
            'endpoint_types': endpoint.get('types') or [],
            'security_policy': raw.get('securityPolicy'),
            'tls_status': tls_status(raw.get('securityPolicy')),
            'certificate_arns': [raw[name] for name in ('certificateArn', 'regionalCertificateArn') if raw.get(name)],
            'mutual_tls_truststore': (raw.get('mutualTlsAuthentication') or {}).get('truststoreUri'),
            'target': raw.get('regionalDomainName') or raw.get('distributionDomainName'),
            'tags': raw.get('tags') or {},
        }
