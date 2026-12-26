"""Facts of EC2 about a whole account or VPC: whether a default VPC is used, and the defaults of the metadata service."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.gaps import record_gap

PAGE_LIMIT, RESOURCE_LIMIT = 40, 10000


def _count(client, operation, key, **parameters):
    """How many resources a list has. A list that is longer than expected or malformed is an error."""
    number = 0
    for index, page in enumerate(client.get_paginator(operation).paginate(**parameters)):
        if index >= PAGE_LIMIT:
            raise ValueError('P4ADefaultVpcPageCap')
        values = page.get(key) if isinstance(page, dict) else None
        if not isinstance(values, list) or any(not isinstance(value, dict) for value in values):
            raise ValueError('P4ADefaultVpcMalformedPage')
        number += len(values)
        if number > RESOURCE_LIMIT:
            raise ValueError('P4ADefaultVpcResourceCap')
    return number


def _usage(client, vpc_id):
    def only(name):
        return [{'Name': name, 'Values': [vpc_id]}]
    gateways = _count(client, 'describe_internet_gateways', 'InternetGateways', Filters=only('attachment.vpc-id'))
    # Managed-resource ENIs may otherwise be hidden from the census, leading to a false "unused default VPC" candidate.
    interfaces = _count(client, 'describe_network_interfaces', 'NetworkInterfaces', Filters=only('vpc-id'),
                        IncludeManagedResources=True)
    return {'status': 'complete', 'igw_count': gateways, 'eni_count': interfaces}


class EC2AccountFacade(AWSBaseFacade):
    def _client(self, region):
        return AWSFacadeUtils.get_client('ec2', self.session, region)

    async def get_default_vpc_usage(self, region, vpc_id):
        """Bounded IGW and ENI census; denied/partial inventory stays UNKNOWN."""
        client = self._client(region)
        if client is None:
            return {'status': 'unknown'}
        try:
            return await run_concurrently(lambda: _usage(client, vpc_id))
        except Exception as exc:
            AWSFacadeUtils.record_listing_failure('ec2', exc, 'P4ADefaultVpcInventory')
            record_gap('partial', 'vpc', 'P4ADefaultVpcCollectionIncomplete')
            return {'status': 'unknown'}

    async def get_instance_metadata_defaults(self, region):
        """Read-only account-level IMDS defaults; failure must remain UNKNOWN."""
        client = self._client(region)
        if client is None:
            return None
        try:
            result = await run_concurrently(client.get_instance_metadata_defaults)
            # Boto3 returns the actual account settings nested in AccountLevel.
            # Never interpret an absent/malformed nested payload as an empty
            # but successfully inspected account configuration.
            if not isinstance(result, dict) or not isinstance(
                    result.get('AccountLevel'), dict):
                raise ValueError('MalformedEC2MetadataDefaults')
            return result['AccountLevel']
        except Exception as exc:
            AWSFacadeUtils.record_listing_failure('ec2', exc, 'GetInstanceMetadataDefaults')
            report_failure('Unable to inspect account-level IMDS defaults: ' +
                           type(exc).__name__)
            return None
