"""The roles of an account."""
from piarun.providers.aws.resources.iam.listed import IAMList
from piarun.providers.aws.resources.iam.trust_review import review_trust

RENAMED = (
    ('RoleId', 'id'), ('RoleName', 'name'), ('Arn', 'arn'), ('Description', 'description'), ('Path', 'path'),
    ('CreateDate', 'create_date'), ('MaxSessionDuration', 'max_session_duration'))
UNCHANGED = (
    'instance_profiles', 'instance_profiles_inventory_status', 'instances_count', 'inline_policies', 'inline_policies_count',
    'inline_policy_collection_status', 'assume_role_policy', 'permissions_boundary', 'attached_managed_policy_arns')
STATUSES = ('role_boundary_collection_status', 'attached_managed_policy_collection_status')


class Roles(IAMList):
    async def fetch_all(self):
        await self._keep(self.facade.iam.get_roles(), self._parse_role)

    def _parse_role(self, raw_role):
        role = {target: raw_role.get(source) for source, target in RENAMED}
        role.update({name: raw_role.get(name) for name in UNCHANGED})
        role.update({name: raw_role.get(name, 'unknown') for name in STATUSES})
        role['service_trust_scope_status'] = review_trust(role['assume_role_policy'], role['arn'])
        if raw_role['tags']['Tags']:
            role['Tags'] = raw_role['tags']['Tags']
        return role['id'], role
