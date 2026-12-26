"""The Classic Load Balancers of a VPC."""
from piarun.providers.aws import get_keys, get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInVpc

UNCHANGED = ('DNSName', 'CreatedTime', 'AvailabilityZones', 'Subnets', 'Scheme', 'attributes')


class LoadBalancers(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.elb.get_load_balancers(self.region, self.vpc), self._parse_load_balancer)

    def _parse_load_balancer(self, raw_balancer):
        name = raw_balancer['LoadBalancerName']
        listeners = [description['Listener'] for description in raw_balancer['ListenerDescriptions']]
        balancer = {
            'name': name, 'arn': self._arn('elb', self.facade.owner_id, 'load-balancer', name),
            'security_groups': [{'GroupId': group} for group in raw_balancer['SecurityGroups']],
            'listeners': {listener['LoadBalancerPort']: listener for listener in listeners},
            'instances': [instance['InstanceId'] for instance in raw_balancer['Instances']]}
        get_keys(raw_balancer, balancer, UNCHANGED)
        if raw_balancer.get('Tags'):
            balancer['tags'] = {tag['Key']: tag['Value'] for tag in raw_balancer['Tags']}
        return get_non_provider_id(name), balancer
