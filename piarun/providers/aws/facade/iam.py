"""Users, groups, roles and policies of IAM, each with its details."""
from functools import partial

from piarun.providers.aws import (
    AWSFacadeUtils, IncompleteList, get_and_set_concurrently, normalize_policy_statements, report_failure, run_concurrently)
from piarun.providers.aws.facade.iam_account import IAMAccountFacade
from piarun.providers.aws.facade.iam_inline import IAMInlineFacade
from piarun.providers.aws.facade.iam_report import IAMReportFacade
from piarun.providers.aws.facade.listings import every_page
from piarun.providers.aws.gaps import error_code

# key of ListEntitiesForPolicy: name in the report, and how the fields of an entry begin
ENTITIES = {'PolicyGroups': ('groups', 'Group'), 'PolicyRoles': ('roles', 'Role'), 'PolicyUsers': ('users', 'User')}


class IAMFacade(IAMAccountFacade, IAMInlineFacade, IAMReportFacade):
    async def get_users(self) -> list[dict]:
        users = await self._pages('list_users', 'Users')
        await get_and_set_concurrently([
            partial(self._add_inline_policies, iam_resource_type='user'),
            self._get_and_set_p4b2_user_groups,
            self._get_and_set_p4b2_user_details,
            partial(self._get_and_set_p4b2_managed_attachments, entity_type='user'),
            self._add_user_tags,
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
            trust = normalize_policy_statements(role.pop('AssumeRolePolicyDocument'))
            role.update(assume_role_policy={'PolicyDocument': trust}, instances_count='N/A')  # EC2 sets the count later.
        await get_and_set_concurrently([
            partial(self._add_inline_policies, iam_resource_type='role'),
            self._add_instance_profiles,
            self._add_role_tags,
            self._get_and_set_p4b_role_details,
            self._get_and_set_p4b_attached_policies], roles)
        return roles

    async def get_policies(self) -> list[dict]:
        """Only policies that are attached to something."""
        policies = await self._pages('list_policies', 'Policies', OnlyAttached=True)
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

    async def _add_user_tags(self, user):
        user['tags'] = await self._tags('list_user_tags', UserName=user['UserName'])

    async def _add_role_tags(self, role):
        role['tags'] = await self._tags('list_role_tags', RoleName=role['RoleName'])

    async def _tags(self, method, **owner):
        """A failure is for the caller: the base makes the gap from it."""
        return {'Tags': await every_page(self._client(), method, 'Tags', **owner), 'IsTruncated': False}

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
        user['MFADevices'] = await self.get_user_mfa_devices(user['UserName'])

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
        try:
            answer = await self._ask('get_policy_version', PolicyArn=policy['Arn'], VersionId=policy['DefaultVersionId'])
            policy['PolicyDocument'] = normalize_policy_statements(answer['PolicyVersion']['Document'])
        except Exception as error:
            report_failure(f'IAM GetPolicyVersion failed for {policy.get("Arn")}: {type(error).__name__}: {error}')
            return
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
