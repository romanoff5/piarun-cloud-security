"""The managed policies that are attached to something."""
from piarun.providers.aws.resources.iam.listed import IAMList


class Policies(IAMList):
    async def fetch_all(self):
        await self._keep(self.facade.iam.get_policies(), self._parse_policy)

    def _parse_policy(self, raw_policy):
        arn = raw_policy['Arn']
        of_aws = arn.startswith(f'arn:{self.facade.partition}:iam::aws:')
        return raw_policy['PolicyId'], {
            'id': raw_policy['PolicyId'], 'name': raw_policy['PolicyName'], 'arn': arn,
            'management': 'AWS' if of_aws else 'Customer',
            'PolicyDocument': raw_policy.get('PolicyDocument'), 'attached_to': raw_policy.get('attached_to')}  # None: unknown.
