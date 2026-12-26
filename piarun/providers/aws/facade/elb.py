"""Classic Load Balancers and their policies."""
from piarun.providers.aws import AWSFacadeUtils, map_concurrently, run_concurrently
from piarun.providers.aws.facade.load_balancers import LoadBalancersFacade


class ELBFacade(LoadBalancersFacade):
    SCOPE = 'elb'
    VPC_FIELD = 'VPCId'

    async def _listed(self, region):
        return await AWSFacadeUtils.get_all_pages(
            'elb', region, self.session, 'describe_load_balancers', 'LoadBalancerDescriptions')

    def _details(self, region):
        client = AWSFacadeUtils.get_client('elb', self.session, region)

        def attributes(balancer):
            answer = client.describe_load_balancer_attributes(LoadBalancerName=balancer['LoadBalancerName'])
            return answer['LoadBalancerAttributes']

        def tags(balancer):
            return client.describe_tags(LoadBalancerNames=[balancer['LoadBalancerName']])['TagDescriptions'][0]['Tags']
        return {'attributes': attributes, 'Tags': tags}

    async def get_policies(self, region: str) -> list:
        """The policies that listeners use, once for each load balancer. `load_balancers` names it."""
        found = await map_concurrently(self._policies_of, await self._in_region(region), region=region)
        return [policy for policies in found for policy in policies]

    async def _policies_of(self, balancer, region):
        name = balancer['LoadBalancerName']
        used = sorted({policy for listener in balancer['ListenerDescriptions']
                       for policy in listener.get('PolicyNames') or []})
        if not used:
            return []  # Without names AWS would describe every policy of the load balancer.
        try:
            client = AWSFacadeUtils.get_client('elb', self.session, region)
            answer = await run_concurrently(
                lambda: client.describe_load_balancer_policies(LoadBalancerName=name, PolicyNames=used))
            return [{**policy, 'load_balancers': [name]} for policy in answer['PolicyDescriptions']]
        except Exception as error:
            self._failed(error, 'describe_load_balancer_policies', region)
            return []
