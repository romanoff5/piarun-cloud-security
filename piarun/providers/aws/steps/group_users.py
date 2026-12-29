"""Which resources use a security group."""
from functools import partial
import logging
from typing import NamedTuple

from piarun.providers.aws import ec2_classic, report_failure
from piarun.providers.aws.steps.security_groups import security_group
from piarun.providers.aws.steps.walk import EMPTY, MISSING, join_each, reported


class Use(NamedTuple):
    """Where resources of one kind name their state and their groups."""

    service: str
    kind: str
    state: str | None
    groups: tuple[str, ...]
    group_id: str | None  # The field of an entry with the ID of the group. None if the entry is the ID.


USES = (
    Use('emr', 'clusters', 'Status.State',
        ('Ec2InstanceAttributes.EmrManagedMasterSecurityGroup', 'Ec2InstanceAttributes.EmrManagedSlaveSecurityGroup'), None),
    Use('ec2', 'network_interfaces', None, ('Groups',), 'GroupId'),
    Use('elb', 'elbs', 'Scheme', ('security_groups',), 'GroupId'),
    Use('elbv2', 'lbs', 'State.Code', ('security_groups',), 'GroupId'),
    Use('elasticache', 'clusters', 'CacheClusterStatus', ('SecurityGroups',), 'SecurityGroupId'),
    Use('rds', 'instances', 'DBInstanceStatus', ('VpcSecurityGroups',), 'VpcSecurityGroupId'),
    Use('redshift', 'clusters', 'ClusterStatus', ('VpcSecurityGroups',), 'VpcSecurityGroupId'))

ENDED = ('TERMINATED', 'TERMINATED_WITH_ERRORS')  # AWS still lists such a cluster when its groups are deleted.


def name_users_of_groups(data):
    for use in USES:
        if use.service in data.selected and not data.services[use.service]:
            report_failure(f'The step group-users goes on without {use.service}: there is no data of it')
        elif use.service in data.selected:
            join_each(f'The security groups in {use.service}', data.services[use.service],
                      f'regions.*.vpcs.*.{use.kind}.*', partial(_name_user, data, use), fails=EMPTY)


def _name_user(data, use, keys, resource):
    region, vpc, key = keys
    state = _value(resource, use.state) if use.state else None
    state = state.replace('.', '_') if state else None
    for field in use.groups:
        with reported(f'{field} of {key} in {use.service}, {region}, {vpc}'):
            for group in _groups(data, use, state, (region, vpc), _group_ids(resource, field, use.group_id)):
                _users(group, use, state).append({'id': key, 'name': resource['name']})


def _value(resource, path):
    for name in path.split('.'):
        resource = resource[name]
    return resource


def _group_ids(resource, field, group_id):
    """A resource without the field uses no group. One value in place of a list is one group."""
    try:
        found = _value(resource, field)
    except KeyError:
        return
    for entry in found if isinstance(found, list) else [found]:
        yield entry[group_id] if group_id else entry


def _groups(data, use, state, place, group_ids):
    for group_id in group_ids:
        try:
            group = security_group(data, *place, group_id)
        except LookupError:
            if use.service == 'elb' and place[1] == ec2_classic:
                continue  # Without a VPC, a load balancer has a group of AWS that EC2 does not list.
            if use.service == 'emr' and state in ENDED and _is_deleted(data, place, group_id):
                logging.getLogger('scout').debug('A terminated EMR cluster names the deleted security group %s', group_id)
                continue
            raise
        yield group


def _is_deleted(data, place, group_id):
    """Whether EC2 was read and does not have the group. The VPC of a cluster can be unknown, and EC2 does not have it then."""
    region, vpc = place
    vpcs = data.services['ec2']['regions'][region]['vpcs']
    return group_id is not None and (vpc not in vpcs or 'security_groups' in vpcs[vpc])


def _users(group, use, state):
    """The list for the users of this kind and state."""
    kinds = group.setdefault('used_by', {}).setdefault(use.service, {}).setdefault('resource_type', {})
    form = dict if state else list
    users = kinds.setdefault(use.kind, form())
    if not isinstance(users, form):
        raise TypeError(f'some {use.kind} have a state and others have none')
    return users.setdefault(state, []) if state else users


def name_build_projects(data):
    """Unlike for other users, the place in the group does not name the service."""
    join_each('The build project', data.services['codebuild'], 'regions.*.build_projects.*', partial(_name_project, data),
              fails=MISSING)


def _name_project(data, keys, project):
    if 'vpc' not in project or 'security_groups' not in project:
        return
    for group_id in project['security_groups']:
        with reported(f'The security group {group_id} of the build project {"/".join(keys)}'):
            user = {'id': project['arn'], 'name': project['name']}
            used_by = security_group(data, keys[0], project['vpc'], group_id).setdefault('used_by', {})
            used_by.setdefault('resource_type', {}).setdefault('codebuild_project', []).append(user)
