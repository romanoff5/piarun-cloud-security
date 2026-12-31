"""Security groups that look unused only because something that can use them was not read (X-68, X-121, X-122)."""
from typing import NamedTuple

from piarun.model.address_ranges import whole_internet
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
    """Say which services may use a group that has no known user, and what is known about its use where a rule asks for it.

    `usage_inventory_status` is for unused groups: nobody can delete a default group, so it is never called unused, and only
    selected services count (X-123). `default_group_use` and `open_group_use` are for default groups with their initial rules
    and for groups that let everyone in: 'known' if something uses the group, 'none' if nothing does, 'unknown' if a possible
    user was not read, 'not_applicable' for all other groups.
    """
    def mark(keys, group):
        unread = [] if group.get('used_by') else _unread(data, keys[0], group)
        _mark(group, unread, [service for service in unread if service != 'ec2' and service in data.selected])
    join_each('The use of the security group', data.services['ec2'], SECURITY_GROUPS, mark)


def _mark(group, unread, selected):
    """unread: services that can use the group and were not read, if it has no known user. selected: the ones of this scan."""
    use = 'known' if group.get('used_by') else 'unknown' if unread else 'none'
    is_default, is_open = group.get('name') == 'default', _lets_everyone_in(group)
    group['default_group_use'] = _if_asked(_is_or_may_be_initial(group), use)
    group['open_group_use'] = _if_asked(is_open, use)
    if selected and not is_default:
        group['usage_inventory_status'] = 'failed'
    group.pop('usage_unread_services', None)  # Of a saved report.
    named = unread if is_default or is_open else selected
    if named:
        group['usage_unread_services'] = named


def _if_asked(is_asked, use):
    return use if is_asked else 'not_applicable'


def _is_or_may_be_initial(group):
    """Whether this is a default group with its initial rules. Without a name or without the rules, it may be one."""
    return group.get('name') in ('default', None) and group.get('is_default_configuration') is not False


def _lets_everyone_in(group):
    """Whether a port, any port, is open to every address. Two halves of the internet count, as in the rules."""
    protocols = ((group.get('rules') or {}).get('ingress') or {}).get('protocols') or {}
    return any(whole_internet({entry['CIDR'] for entry in port.get('cidrs', [])})
               for protocol in protocols.values() for port in protocol.get('ports', {}).values())


def _unread(data, region, group):
    """Services that can use the group and were not read. "ec2" stands for its network interfaces.

    A service that was not selected was not read either: "nothing uses it" is a claim about all.
    """
    complete = group.get('usage_inventory_status') == 'complete'
    earlier = group.get('usage_unread_services')  # In a saved report, the status can be "failed" for another service.
    return ['ec2'] * (not complete and (not earlier or 'ec2' in earlier)) + [
        source.service for source in SOURCES
        if source.service not in data.selected or _is_unread(data.services[source.service], source, region)]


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
