"""The public addresses of databases, and those of caches, which only a VPC can reach."""
from piarun.providers.aws.steps.surface import Answers, add_groups, shown_address, surface_of
from piarun.providers.aws.steps.walk import EMPTY, join_each


def show_databases(data, service, kind):
    """kind: the name of the databases in a VPC of the service"""
    def join(keys, database):
        surface = surface_of(data, service)
        if database.get('PubliclyAccessible'):
            group_ids = [group['VpcSecurityGroupId'] for group in database['VpcSecurityGroups']]
            _show(data, surface, keys[:2], database['Endpoint'], group_ids)
    join_each(f'The address in {service}', data.services[service], f'regions.*.vpcs.*.{kind}.*', join, fails=EMPTY)


def show_caches(data):
    """A cache with one address for all nodes has a `ConfigurationEndpoint`. Every node of the others has its own."""
    def join(keys, cache):
        surface = surface_of(data, 'elasticache')
        nodes = [node['Endpoint'] for node in cache.get('CacheNodes') or [] if node.get('Endpoint')]
        group_ids = [group['SecurityGroupId'] for group in cache.get('SecurityGroups') or []]
        for endpoint in [cache['ConfigurationEndpoint']] if cache.get('ConfigurationEndpoint') else nodes:
            _show(data, surface, keys[:2], endpoint, group_ids)['vpc_only'] = True
    join_each('The address in elasticache', data.services['elasticache'], 'regions.*.vpcs.*.clusters.*', join, fails=EMPTY)


def _show(data, surface, place, endpoint, group_ids):
    answers = Answers([(str(int(endpoint['Port'])), ('TCP',))])  # A port of None is an error.
    shown = shown_address(surface, endpoint['Address'])
    add_groups(data, shown, place, group_ids, answers)
    return shown
