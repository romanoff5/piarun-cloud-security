"""Policies that are written into a user, group or role."""
from piarun.providers.aws import AWSFacadeUtils, get_non_provider_id, normalize_policy_statements, run_concurrently
from piarun.providers.aws.facade.iam_principals import IAMPrincipalsFacade

PAGES, NAMES = 20, 500
# The names of the operations are written out, because tools/aws_minimal_policy.py looks for them.
OPERATIONS = {
    'user': ('UserName', 'list_user_policies', 'get_user_policy'),
    'group': ('GroupName', 'list_group_policies', 'get_group_policy'),
    'role': ('RoleName', 'list_role_policies', 'get_role_policy')}


def _policy_names(listing, parameters):
    """Every name that this List*Policies operation returns. A page that cannot be used is an error, not the end."""
    names, following = set(), {}
    for _ in range(PAGES):
        page = listing(**parameters, **following)
        rows = page.get('PolicyNames') if isinstance(page, dict) else None
        if not isinstance(rows, list) or any(not isinstance(n, str) for n in rows):
            raise ValueError('IAMInlinePolicyMalformedPage')
        names.update(rows)
        if len(names) > NAMES:
            raise ValueError('IAMInlinePolicyItemCap')
        if not page.get('IsTruncated', False):
            return sorted(names)
        marker = page.get('Marker')
        if not isinstance(marker, str) or not marker:
            raise ValueError('IAMInlinePolicyMissingMarker')
        following = {'Marker': marker}
    raise ValueError('IAMInlinePolicyPageCap')


def _document(answer):
    """The document in the answer of a Get*Policy operation."""
    if not isinstance(answer, dict) or not isinstance(answer.get('PolicyDocument'), dict):
        raise ValueError('IAMInlinePolicyMalformedDocument')
    return answer['PolicyDocument']


class IAMInlineFacade(IAMPrincipalsFacade):
    async def _add_inline_policies(self, resource, iam_resource_type):
        """The policies are complete only after every document was read. Those read before a failure stay."""
        resource.update(inline_policy_collection_status='unknown', inline_policies={})
        client = self._client()
        if client is None:
            return
        try:
            await self._read_inline_policies(client, resource, *OPERATIONS[iam_resource_type])
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('iam', error, 'IAMInlinePolicyInventory')
            return
        resource.update(
            inline_policy_collection_status='complete', inline_policies_count=len(resource['inline_policies']))

    async def _read_inline_policies(self, client, resource, name_field, listing, reading):
        owner = {name_field: resource[name_field]}
        for name in await run_concurrently(lambda: _policy_names(getattr(client, listing), owner)):
            answer = await run_concurrently(lambda name=name: getattr(client, reading)(**owner, PolicyName=name))
            resource['inline_policies'][get_non_provider_id(name)] = {
                'PolicyDocument': normalize_policy_statements(_document(answer)), 'name': name}
