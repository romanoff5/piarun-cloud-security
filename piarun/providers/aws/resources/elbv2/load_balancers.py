"""The load balancers of a VPC with their listeners, targets and web ACLs."""
from piarun.providers.aws import AWSCompositeResources, get_non_provider_id
from piarun.providers.aws.resources.elbv2.details import add_targets, add_web_acls
from piarun.providers.aws.resources.elbv2.listeners import Listeners
from piarun.providers.aws.resources.listed import ListedInVpc, renamed


class LoadBalancers(ListedInVpc, AWSCompositeResources):
    _children = [(Listeners, 'listeners')]

    async def fetch_all(self):
        facade = self.facade.elbv2
        await self._keep(facade.get_load_balancers(self.region, self.vpc), self._parse_load_balancer)
        await self._fetch_children_of_all_resources(resources=self, scopes={
            key: {'region': self.region, 'load_balancer_arn': balancer['arn']} for key, balancer in self.items()})
        await add_targets(facade, self.region, self.values())
        await add_web_acls(facade, self.region, self.values())
        for balancer in self.values():
            balancer['listener_protocols'] = [
                listener.get('Protocol') for listener in (balancer.get('listeners') or {}).values()]

    def _parse_load_balancer(self, raw_balancer):
        balancer = renamed(raw_balancer, arn='LoadBalancerArn', name='LoadBalancerName')
        balancer['security_groups'] = [{'GroupId': group} for group in balancer.pop('SecurityGroups', None) or []]
        if balancer.get('Tags'):
            balancer['tags'] = {tag['Key']: tag['Value'] for tag in balancer.pop('Tags')}
        balancer['isNetwork'] = balancer['Type'] == 'network'
        balancer['listener_protocols'] = []
        return get_non_provider_id(balancer['name']), balancer
