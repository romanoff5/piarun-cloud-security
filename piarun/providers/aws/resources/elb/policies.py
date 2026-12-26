"""The policies that Classic Load Balancers of a Region use."""
from collections import Counter

from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.elb.tls_policies import distinct, policy_verdict
from piarun.providers.aws.resources.listed import ListedInRegion, renamed


class Policies(ListedInRegion):
    async def fetch_all(self):
        policies = distinct(await self.facade.elb.get_policies(self.region))
        entries = Counter(name for name, _ in policies)
        for (name, content), raw_policy in policies.items():
            key, policy = self._parse_policy(raw_policy)
            # Load balancers can have different policies of one name. Then the name alone is no ID.
            self[key if entries[name] == 1 else get_non_provider_id(name + content)] = policy

    def _parse_policy(self, raw_policy):
        policy = renamed(raw_policy, name='PolicyName')
        policy['reference_security_policy'] = policy_verdict(raw_policy)
        policy['arn'] = self._arn('elb', '', 'policy', policy['name'])
        return get_non_provider_id(policy['name']), policy
