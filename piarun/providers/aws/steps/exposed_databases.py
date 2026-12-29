"""The public addresses of databases, and those of caches."""
from piarun.providers.aws.steps.surface import add_groups, shown_address, surface_of
from piarun.providers.aws.steps.walk import EMPTY, join_each


def show_databases(data, service, kind):
    """kind: the name of the databases in a VPC of the service"""
    def join(keys, database):
        surface, endpoint = surface_of(data, service), _endpoint(database)
        if endpoint:
            address, group_ids, port = endpoint
            add_groups(data, shown_address(surface, address), keys[:2], group_ids, [port])
    join_each(f'The address in {service}', data.services[service], f'regions.*.vpcs.*.{kind}.*', join, fails=EMPTY)


def _endpoint(database):
    """Address, IDs of the security groups and port, or None if there is nothing to show. A port of None is an error."""
    if database.get('PubliclyAccessible'):
        endpoint, groups, field = database['Endpoint'], database['VpcSecurityGroups'], 'VpcSecurityGroupId'
        address = endpoint['Address']
    elif 'ConfigurationEndpoint' in database:
        endpoint, groups, field = database['ConfigurationEndpoint'], database.get('SecurityGroups', []), 'SecurityGroupId'
        address = endpoint['Address'].replace('.cfg', '')
    else:
        return None
    return address, [group[field] for group in groups], int(endpoint['Port'])
