"""The distributions of CloudFront, which have no Region."""
from piarun.providers.aws.resources.cloudfront.origins import origin_protocol_policies
from piarun.providers.aws.resources.listed import ListedResources, picked

FIELDS = {
    'id': 'Id', 'name': 'Id', 'arn': 'ARN', 'aliases': 'Aliases', 'status': 'Status', 'cache_behaviors': 'CacheBehaviors',
    'restrictions': 'Restrictions', 'origins': 'Origins', 'domain_name': 'DomainName', 'web_acl_id': 'WebACLId',
    'price_class': 'PriceClass', 'enabled': 'Enabled', 'default_cache_behavior': 'DefaultCacheBehavior',
    'is_ipv6_enabled': 'IsIPV6Enabled', 'comment': 'Comment', 'http_version': 'HttpVersion',
    'viewer_certificate': 'ViewerCertificate', 'custom_error_responses': 'CustomErrorResponses',
    'last_modified_time': 'LastModifiedTime', 'origin_groups': 'OriginGroups'}


class Distributions(ListedResources):
    async def fetch_all(self):
        await self._keep(self.facade.cloudfront.get_distributions(), self._parse_distributions)

    def _parse_distributions(self, raw):
        distribution = picked(raw, **FIELDS)
        distribution['origin_protocol_policies'] = origin_protocol_policies(distribution['origins'])
        return distribution['id'], distribution
