"""Application, network and gateway load balancers and their listeners."""
import logging

from piarun.providers.aws import AWSFacadeUtils
from piarun.providers.aws.facade.elbv2_details import ELBv2DetailsFacade
from piarun.providers.aws.facade.load_balancers import LoadBalancersFacade


class ELBv2Facade(LoadBalancersFacade, ELBv2DetailsFacade):
    SCOPE = 'elbv2'
    VPC_FIELD = 'VpcId'

    async def _listed(self, region):
        return await self._every(region, 'describe_load_balancers', 'LoadBalancers')

    async def _every(self, region, operation, key, **parameters):
        """All entries of a list of ELBv2."""
        return await AWSFacadeUtils.get_all_pages('elbv2', region, self.session, operation, key, **parameters)

    def _details(self, region):
        client = AWSFacadeUtils.get_client('elbv2', self.session, region)

        def attributes(balancer):
            return client.describe_load_balancer_attributes(LoadBalancerArn=balancer['LoadBalancerArn'])['Attributes']

        def tags(balancer):
            return client.describe_tags(ResourceArns=[balancer['LoadBalancerArn']])['TagDescriptions'][0]['Tags']
        return {'attributes': attributes, 'Tags': tags}

    def _detail_failed(self, balancer, field, error):
        if field == 'Tags' and 'LoadBalancerNotFound' in str(error):
            logging.getLogger('scout').warning(
                'The load balancer %s was deleted during the scan', balancer.get('LoadBalancerName'))
        else:
            super()._detail_failed(balancer, field, error)

    async def get_listeners(self, region: str, load_balancer_arn: str) -> list:
        """The listeners of one load balancer. Errors are for the caller."""
        return await self._every(region, 'describe_listeners', 'Listeners', LoadBalancerArn=load_balancer_arn)
