"""The security groups of a VPC."""
from piarun.providers.aws.resources.ec2.security_group_rules import is_default_configuration, rules_of
from piarun.providers.aws.resources.listed import ListedInVpc


class SecurityGroups(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.ec2.get_security_groups(self.region, self.vpc), self._parse_security_group)

    def _parse_security_group(self, raw):
        key, owner = raw['GroupId'], raw['OwnerId']
        group = {
            'id': key, 'name': raw['GroupName'], 'description': raw['Description'], 'owner_id': owner,
            'arn': self._arn('ec2', owner, 'security-group', key),
            'rules': {'ingress': rules_of(raw['IpPermissions']), 'egress': rules_of(raw['IpPermissionsEgress'])},
            'is_default_configuration': is_default_configuration(raw)}
        if 'Tags' in raw:
            group['tags'] = {tag['Key']: tag['Value'] for tag in raw['Tags']}
        return key, group
