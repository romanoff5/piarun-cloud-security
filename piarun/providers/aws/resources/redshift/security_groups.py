"""The security groups that Redshift has for clusters outside a VPC."""
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


class ClusterSecurityGroups(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.redshift.get_cluster_security_groups(self.region), self._parse_security_group)

    def _parse_security_group(self, raw_group):
        group = renamed(raw_group, name='ClusterSecurityGroupName')
        return group['name'], group
