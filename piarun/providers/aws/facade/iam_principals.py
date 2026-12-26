"""Details of users, groups and roles that need to say whether they are complete.

A denied read must not silently become "no boundary", "no group" or "no managed policy".
"""
from typing import NamedTuple

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, run_concurrently


class Limit(NamedTuple):
    """name: begin of the reasons. More pages or items than this are an error, and the list is unknown."""
    name: str
    pages: int
    items: int


MEMBERSHIPS = Limit('P4B2GroupMembership', 25, 1500)
ATTACHMENTS = Limit('P4B2ManagedAttachment', 20, 500)
ATTACHED_TO = {'user': ('list_attached_user_policies', 'UserName'), 'group': ('list_attached_group_policies', 'GroupName')}
ROLE_ATTACHMENTS = Limit('P4BAttachedPolicies', 20, 500)


def _values(pages, key, value_of, limit):
    """What value_of finds in every row of the pages."""
    values = []
    for index, page in enumerate(pages):
        if index >= limit.pages:
            raise ValueError(limit.name + 'PageCap')
        rows = page.get(key) if isinstance(page, dict) else None
        if not isinstance(rows, list):
            raise ValueError(limit.name + 'Malformed')
        for row in rows:
            values.append(value_of(row, limit))
            if len(values) > limit.items:
                raise ValueError(limit.name + 'ItemCap')
    return values


def _group_name(row, limit):
    name = row.get('GroupName') if isinstance(row, dict) else None
    if not isinstance(name, str) or not name:
        raise ValueError(limit.name + 'InvalidName')
    return name


def _policy_arn(row, limit):
    arn = row.get('PolicyArn') if isinstance(row, dict) else None
    if not isinstance(arn, str) or ':policy/' not in arn:
        raise ValueError(limit.name + 'InvalidArn')
    return arn


def _boundary(response, key, arn):
    """The permissions boundary in the answer of GetUser or GetRole, or None if there is none."""
    item = response.get(key) if isinstance(response, dict) else None
    if not isinstance(item, dict) or item.get('Arn') != arn:
        raise ValueError(f'P4BMalformedGet{key}')
    boundary = item.get('PermissionsBoundary')
    if boundary is not None and (
            not isinstance(boundary, dict) or
            not isinstance(boundary.get('PermissionsBoundaryArn'), str) or
            not boundary['PermissionsBoundaryArn']):
        raise ValueError('P4BMalformedPermissionsBoundary')
    return boundary


class IAMPrincipalsFacade(AWSBaseFacade):
    def _client(self):
        return AWSFacadeUtils.get_client('iam', self.session)

    async def _verified(self, target, field, status_field, operation, read):
        """Set field to read(client) and its status to complete. After a failure the status stays unknown, with a gap."""
        target[status_field] = 'unknown'
        client = self._client()
        if client is None:
            return
        try:
            target[field] = await run_concurrently(lambda: read(client))
            target[status_field] = 'complete'
        except Exception as exc:
            AWSFacadeUtils.record_listing_failure('iam', exc, operation)

    async def _get_and_set_p4b2_user_groups(self, user):
        """Exact, bounded group membership. Never infer empty on API failure."""
        def read(client):
            pages = client.get_paginator('list_groups_for_user').paginate(UserName=user['UserName'])
            return sorted(set(_values(pages, 'Groups', _group_name, MEMBERSHIPS)))
        user['groups'] = []
        await self._verified(user, 'groups', 'p4b2_membership_status', 'P4B2ListGroupsForUser', read)

    async def _get_and_set_p4b2_user_details(self, user):
        """Read user's boundary; ListUsers is not authoritative for this field."""
        user['p4b2_boundary'] = None
        await self._verified(user, 'p4b2_boundary', 'p4b2_boundary_status', 'P4B2GetUser', lambda client: _boundary(
            client.get_user(UserName=user['UserName']), 'User', user.get('Arn')))

    async def _get_and_set_p4b2_managed_attachments(self, entity, entity_type):
        """Explicit role-independent IAM principal attachment census."""
        def read(client):
            pages = client.get_paginator(operation).paginate(**{name: entity[name]})
            return sorted(set(_values(pages, 'AttachedPolicies', _policy_arn, ATTACHMENTS)))
        operation, name = ATTACHED_TO[entity_type]
        entity['p4b2_managed_arns'] = []
        await self._verified(entity, 'p4b2_managed_arns', 'p4b2_managed_status', 'P4B2ListAttachedPolicies', read)

    async def _get_and_set_p4b_role_details(self, role):
        """Read GetRole for boundary (not returned by ListRoles); fail closed."""
        role['permissions_boundary'] = None
        await self._verified(
            role, 'permissions_boundary', 'role_boundary_collection_status', 'P4BGetRole', lambda client: _boundary(
                client.get_role(RoleName=role['RoleName']), 'Role', role.get('Arn')))

    async def _get_and_set_p4b_attached_policies(self, role):
        """Bounded exact role attachment census; no missing=empty ambiguity."""
        def fetch(client):
            arns = _values(client.get_paginator('list_attached_role_policies').paginate(RoleName=role['RoleName']),
                           'AttachedPolicies', _policy_arn, ROLE_ATTACHMENTS)
            if len(set(arns)) != len(arns):
                raise ValueError('P4BAttachedPoliciesDuplicateArn')
            return sorted(arns)
        role['attached_managed_policy_arns'] = []
        await self._verified(role, 'attached_managed_policy_arns', 'attached_managed_policy_collection_status',
                             'P4BListAttachedRolePolicies', fetch)
