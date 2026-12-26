"""The managed policies: all of the customer, and those of AWS that are attached to something."""
from piarun.providers.aws.resources.iam.listed import IAMList

# None if AWS did not say it.
OR_UNKNOWN = (
    ('PolicyDocument', 'PolicyDocument'), ('attached_to', 'attached_to'), ('AttachmentCount', 'attachment_count'),
    ('PermissionsBoundaryUsageCount', 'permissions_boundary_usage_count'))


class Policies(IAMList):
    async def fetch_all(self):
        await self._keep(self.facade.iam.get_policies(), self._parse_policy)

    def _parse_policy(self, raw_policy):
        arn = raw_policy['Arn']
        of_aws = arn.startswith(f'arn:{self.facade.partition}:iam::aws:')
        return raw_policy['PolicyId'], {
            'id': raw_policy['PolicyId'], 'name': raw_policy['PolicyName'], 'arn': arn,
            'management': 'AWS' if of_aws else 'Customer',
            **{target: raw_policy.get(source) for source, target in OR_UNKNOWN}}
