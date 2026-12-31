"""Security groups that look unused only because something that can use them was not read (X-68, X-121)."""
from typing import NamedTuple

from piarun.providers.aws.steps.group_users import ENDED
from piarun.providers.aws.steps.security_groups import SECURITY_GROUPS
from piarun.providers.aws.steps.walk import join_each


class Source(NamedTuple):
    """Resources of a Region that can name a security group without having a network interface."""

    service: str
    kind: str
    by_vpc: bool


# Load balancers, databases and caches always have an interface, and EC2 lists those. These resources can be without one:
# a cluster that starts, a project between two builds, and a function that nobody called for weeks.
SOURCES = (Source('emr', 'clusters', True), Source('codebuild', 'build_projects', False),
           Source('awslambda', 'functions', False))


def mark_unknown_usage(data):
    """Say which services may use a group that has no known user. Its use is unknown then, and it does not count as unused.

    A group with a known user stays as it is. Nobody can delete a default group, so it is never called unused; what is known
    about its use has a field of its own.
    """
    def mark(keys, group):
        group['default_group_use'] = _use_of_default_group(data, keys[0], group)
        unread = [source.service for source in SOURCES
                  if source.service in data.selected and _is_unread(data.services[source.service], source, keys[0])]
        if unread and not group.get('used_by') and group.get('name') != 'default':
            group.update(usage_inventory_status='failed', usage_unread_services=unread)
    join_each('The use of the security group', data.services['ec2'], SECURITY_GROUPS, mark)


def _use_of_default_group(data, region, group):
    """'known' if something uses the group, 'none' if nothing does, and 'unknown' if a possible user was not read.

    'not_applicable': another group, or one whose initial rules are gone. Then the use does not matter.
    A service that was not selected was not read either. The group names it, because "nothing uses it" is a claim about all.
    """
    if group.get('name') != 'default':
        return 'not_applicable'
    group.pop('usage_unread_services', None)  # Of a saved report.
    if not group.get('used_by'):
        unread = [] if group.get('usage_inventory_status') == 'complete' else ['ec2']  # Its network interfaces.
        unread += [source.service for source in SOURCES if source.service not in data.selected
                   or _is_unread(data.services[source.service], source, region)]
        if unread:
            group['usage_unread_services'] = unread
    if group.get('is_default_configuration') is False:
        return 'not_applicable'
    return 'known' if group.get('used_by') else 'unknown' if 'usage_unread_services' in group else 'none'


def _is_unread(service, source, name):
    """Whether a list of the Region, or a resource in it, could not be read. A Region that the service does not have has none."""
    if not service or 'regions' not in service:
        return True
    region = service['regions'].get(name, {})
    if region.get(f'{source.kind}_inventory_status') == 'failed':
        return True
    places = region.get('vpcs', {}).values() if source.by_vpc else [region]
    return any(_may_name_groups(resource) for place in places for resource in place.get(source.kind, {}).values())


def _may_name_groups(resource):
    """A terminated cluster uses no group any more, whatever its details say."""
    return (resource.get('details_collection_status') == 'failed'
            and (resource.get('Status') or {}).get('State') not in ENDED)
