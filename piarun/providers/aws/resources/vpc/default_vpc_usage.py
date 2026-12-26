"""What is known about VPCs besides their own fields: whether flow logs were read, and whether a default VPC is used."""
from piarun.providers.aws import IncompleteList
from piarun.providers.aws.resources.vpc.p4a_default_vpc import classify_default_vpc_gateway


async def add_usage(facade, region, vpcs):
    flow_logs = await facade.get_flow_logs(region)
    for vpc in vpcs:
        vpc['flow_logs_inventory_status'] = 'failed' if isinstance(flow_logs, IncompleteList) else 'complete'
        if vpc.get('default') is True:
            evidence = await facade.get_default_vpc_usage(region, vpc['id'])
        else:
            evidence = {'status': 'not_applicable' if vpc.get('default') is False else 'unknown'}
        vpc['default_vpc_gateway_status'] = classify_default_vpc_gateway(vpc.get('default'), evidence)
        vpc['default_vpc_gateway_inventory_status'] = evidence.get('status', 'unknown')
        vpc['default_vpc_igw_count'] = evidence.get('igw_count')
        vpc['default_vpc_eni_count'] = evidence.get('eni_count')
