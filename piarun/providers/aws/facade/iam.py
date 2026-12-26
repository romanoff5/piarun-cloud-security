"""Users, groups, roles and policies of IAM, each with its details."""
from functools import partial

from piarun.providers.aws import (
    AWSFacadeUtils, IncompleteList, get_and_set_concurrently, normalize_policy_statements, run_concurrently)
from piarun.providers.aws.facade.iam_account import IAMAccountFacade
from piarun.providers.aws.facade.iam_inline import IAMInlineFacade
from piarun.providers.aws.facade.iam_report import IAMReportFacade
from piarun.providers.aws.gaps import error_code, record_gap

# key of ListEntitiesForPolicy: name in the report, and how the fields of an entry begin
ENTITIES = {'PolicyGroups': ('groups', 'Group'), 'PolicyRoles': ('roles', 'Role'), 'PolicyUsers': ('users', 'User')}

# Every policy of the customer, but of the more than thousand policies of AWS only those that are in use.
POLICIES = ({'Scope': 'Local'}, {'Scope': 'AWS', 'OnlyAttached': True})


class IAMFacade(IAMAccountFacade, IAMInlineFacade, IAMReportFacade):
    async def get_users(self) -> list[dict]:
        users = await self._pages('list_users', 'Users')
        await get_and_set_concurrently([
            partial(self._add_inline_policies, iam_resource_type='user'),
            self._get_and_set_p4b2_user_groups,
            self._get_and_set_p4b2_user_details,
            partial(self._get_and_set_p4b2_managed_attachments, entity_type='user'),
            partial(self._add_tags, operation='ListUserTags', method='list_user_tags', name_field='UserName'),
            self._add_user_login_profile,
            self._add_user_access_keys,
            self._add_user_mfa_devices], users)
        return users

    async def get_groups(self) -> list[dict]:
        groups = await self._pages('list_groups', 'Groups')
        await get_and_set_concurrently([
            self._add_group_users,
            partial(self._add_inline_policies, iam_resource_type='group'),
            partial(self._get_and_set_p4b2_managed_attachments, entity_type='group')], groups)
        return groups

    async def get_roles(self) -> list[dict]:
        roles = await self._pages('list_roles', 'Roles')
        for role in roles:
            trust = normalize_policy_statements(role.pop('AssumeRolePolicyDocument', None))
            if trust is None:
                record_gap('partial', 'iam', 'RoleTrustPolicyMissing')
            role.update(assume_role_policy={'PolicyDocument': trust}, instances_count='N/A')  # EC2 sets the count later.
        await get_and_set_concurrently([
            partial(self._add_inline_policies, iam_resource_type='role'),
            self._add_instance_profiles,
            partial(self._add_tags, operation='ListRoleTags', method='list_role_tags', name_field='RoleName'),
            self._get_and_set_p4b_role_details,
            self._get_and_set_p4b_attached_policies], roles)
        return roles

    async def get_policies(self) -> list[dict]:
        """Every policy of the customer, and those of AWS that are attached. If one list fails, the other stays."""
        listed = [policy for choice in POLICIES
                  for policy in await self._listed('ListPolicies', 'list_policies', 'Policies', **choice)]
        policies = list({policy['PolicyId']: policy for policy in listed}.values())
        await get_and_set_concurrently([self._add_document_and_entities], policies)
        return policies

    async def get_password_policy(self) -> dict | None:
        """The policy, None if the account has none, or only a status if it is unknown."""
        try:
            return (await self._ask('get_account_password_policy'))['PasswordPolicy']
        except Exception as error:
            if error_code(error) == 'NoSuchEntity':
                return None
            self._failed('GetAccountPasswordPolicy', error)
            return {'collection_status': 'failed'}

    async def _ask(self, method, **parameters):
        client = self._client()
        return await run_concurrently(lambda: getattr(client, method)(**parameters))

    async def _add_tags(self, resource, operation, method, name_field):
        """Without the status, refused tags would look like a user or role without tags."""
        tags = await self._detail(operation, method, 'Tags', **{name_field: resource[name_field]})
        if tags is None:
            resource['tags_collection_status'] = 'failed'
        else:
            resource.update(tags={'Tags': tags, 'IsTruncated': False}, tags_collection_status='complete')

    async def _add_user_login_profile(self, user):
        status = 'complete'
        try:
            user['LoginProfile'] = (await self._ask('get_login_profile', UserName=user['UserName']))['LoginProfile']
        except Exception as error:
            if error_code(error) != 'NoSuchEntity':  # This code says that the user has no password.
                status = 'failed'
                self._failed('GetLoginProfile', error, UserName=user.get('UserName'))
        user['login_profile_collection_status'] = status

    async def _add_user_access_keys(self, user):
        keys = await self._detail('ListAccessKeys', 'list_access_keys', 'AccessKeyMetadata', UserName=user['UserName'])
        if keys is not None:
            user['AccessKeys'] = keys

    async def _add_user_mfa_devices(self, user):
        user.update(MFADevices=await self.get_user_mfa_devices(user['UserName']))

    async def _add_group_users(self, group):
        members = await self._detail('GetGroup', 'get_group', 'Users', GroupName=group['GroupName'])
        if members is not None:
            group['Users'] = [member['UserId'] for member in members]

    async def _add_instance_profiles(self, role):
        profiles = await self._listed('ListInstanceProfilesForRole', 'list_instance_profiles_for_role', 'InstanceProfiles',
                                      RoleName=role['RoleName'])
        role['instance_profiles'] = {
            profile['InstanceProfileId']: {'arn': profile['Arn'], 'name': profile['InstanceProfileName']}
            for profile in profiles}
        role['instance_profiles_inventory_status'] = 'failed' if isinstance(profiles, IncompleteList) else 'complete'

    async def _add_document_and_entities(self, policy):
        """A document that is None is unknown. What the policy is attached to is worth knowing all the same."""
        policy['PolicyDocument'] = None
        try:
            answer = await self._ask('get_policy_version', PolicyArn=policy['Arn'], VersionId=policy['DefaultVersionId'])
            policy['PolicyDocument'] = normalize_policy_statements(answer['PolicyVersion']['Document'])
        except Exception as error:
            self._failed('GetPolicyVersion', error, PolicyArn=policy.get('Arn'))
        policy['attached_to'] = await self._entities(policy['Arn'])

    async def _entities(self, arn):
        """What a policy is attached to, or None if not all of it was read."""
        try:
            lists = await AWSFacadeUtils.get_multiple_entities_from_all_pages(
                'iam', None, self.session, 'list_entities_for_policy', list(ENTITIES), PolicyArn=arn)
        except Exception as error:
            self._failed('ListEntitiesForPolicy', error, PolicyArn=arn)
            return None
        if any(isinstance(entries, IncompleteList) for entries in lists.values()):
            return None
        return {kind: [{'name': entry[f'{field}Name'], 'id': entry[f'{field}Id']} for entry in lists[key]]
                for key, (kind, field) in ENTITIES.items() if lists[key]}
