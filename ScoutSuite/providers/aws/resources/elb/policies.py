import collections
import json

from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.aws.facade.base import AWSFacade
from ScoutSuite.providers.aws.utils import format_arn
from ScoutSuite.providers.utils import get_non_provider_id
from ScoutSuite.core.rule_evidence import classify_classic_elb_policy


PROTOCOLS = ('Protocol-SSLv3', 'Protocol-TLSv1', 'Protocol-TLSv1.1', 'Protocol-TLSv1.2')
OPTIONS = ('Server-Defined-Cipher-Order',)


def policy_verdict(policy):
    return {'secure': 'modern', 'insecure': 'legacy'}.get(status := classify_classic_elb_policy(policy), status)


def describe_tls_policy(policy):
    """Sort the attributes of a TLS policy, and judge it again: older reports have a name where the verdict belongs."""
    policy['reference_security_policy'] = policy_verdict(policy)
    groups = {'protocols': {}, 'options': {}, 'ciphers': {}}
    for attribute in policy['PolicyAttributeDescriptions']:
        name, value = attribute['AttributeName'], attribute['AttributeValue']
        if name == 'Reference-Security-Policy':
            policy['reference_policy_name'] = value
        else:
            groups['protocols' if name in PROTOCOLS else 'options' if name in OPTIONS else 'ciphers'][name] = value
    if policy['PolicyAttributeDescriptions']:
        policy.update(groups)


def _distinct(raw_policies):
    """Policies by name and content. Load balancers whose policies are equal in both share one entry."""
    policies = {}
    for policy in raw_policies:
        attributes = [(attribute.get('AttributeName'), attribute.get('AttributeValue'))
                      for attribute in policy.get('PolicyAttributeDescriptions') or []]
        content = json.dumps([policy.get('PolicyTypeName'), sorted(attributes, key=str)])
        known = policies.setdefault((policy['PolicyName'], content), {**policy, 'load_balancers': []})
        known['load_balancers'] = sorted({*known['load_balancers'], *policy['load_balancers']})
    return policies


class Policies(AWSResources):
    def __init__(self, facade: AWSFacade, region: str):
        super().__init__(facade)
        self.region = region
        self.partition = facade.partition
        self.service = 'elb'
        self.resource_type = 'policy'

    async def fetch_all(self):
        policies = _distinct(await self.facade.elb.get_policies(self.region))
        uses = collections.Counter(name for name, _ in policies)
        for (name, content), raw_policy in policies.items():
            policy_id, policy = self._parse_policy(raw_policy)
            # Without the content, nobody could say which of the policies with this name an exception means.
            self[policy_id if uses[name] == 1 else get_non_provider_id(name + content)] = policy

    def _parse_policy(self, raw_policy):
        raw_policy['reference_security_policy'] = policy_verdict(raw_policy)
        raw_policy['name'] = raw_policy.pop('PolicyName')
        policy_id = get_non_provider_id(raw_policy['name'])
        raw_policy['arn'] = format_arn(self.partition, self.service, self.region, '', raw_policy['name'], self.resource_type)
        return policy_id, raw_policy
