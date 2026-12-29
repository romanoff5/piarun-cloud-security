"""The users of security groups that AWS lists by Region and not by VPC: Lambda functions, EFS file systems, build projects."""
from functools import partial
import logging

from piarun.providers.aws.steps.group_users import is_deleted
from piarun.providers.aws.steps.security_groups import security_group
from piarun.providers.aws.steps.walk import EMPTY, MISSING, join_each, reported


def name_functions(data):
    """A function keeps the ID of a group that was deleted while nobody called it, so that is no gap."""
    def join(keys, function):
        region, key = keys
        network = function.get('vpc_config') or {}
        for group_id in network.get('SecurityGroupIds') or []:
            place = region, network['VpcId']
            if is_deleted(data, place, group_id):
                logging.getLogger('scout').debug('A Lambda function names the deleted security group %s', group_id)
                continue
            user = {'id': key, 'name': function['name'], 'path': f'awslambda.regions.{region}.functions.{key}'}
            _add(data, place, group_id, ('awslambda', 'functions'), user)
    join_each('The security groups of the Lambda function', data.services['awslambda'], 'regions.*.functions.*', join, fails=EMPTY)


def name_file_systems(data):
    """Every mount target has groups. If they could not be read, the collector has left a gap."""
    def join(region, key, file_system, target):
        for group_id in target.get('SecurityGroups') or []:
            user = {'id': key, 'name': file_system.get('name') or key}
            _add(data, (region, target['VpcId']), group_id, ('efs', 'filesystems'), user)

    def join_targets(keys, file_system):
        join_each(f'The security groups of the file system {"/".join(keys)} at', file_system, 'MountTargets.*',
                  lambda _, target: join(*keys, file_system, target))
    join_each('The security groups of the file system', data.services['efs'], 'regions.*.filesystems.*', join_targets, fails=EMPTY)


def _add(data, place, group_id, kind, user):
    with reported(f'The security group {group_id} of {user["name"]} in {"/".join(place)}'):
        used_by = security_group(data, *place, group_id).setdefault('used_by', {})
        used_by.setdefault(kind[0], {}).setdefault('resource_type', {}).setdefault(kind[1], []).append(user)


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
