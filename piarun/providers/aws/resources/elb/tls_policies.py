"""TLS policies of Classic Load Balancers: what is said about them, and which of them are the same."""
import json

from piarun.model.classic_tls import classify_classic_elb_policy

PROTOCOLS = ('Protocol-SSLv3', 'Protocol-TLSv1', 'Protocol-TLSv1.1', 'Protocol-TLSv1.2')
OPTIONS = ('Server-Defined-Cipher-Order',)


def policy_verdict(policy):
    return {'secure': 'modern', 'insecure': 'legacy'}.get(status := classify_classic_elb_policy(policy), status)


def describe_tls_policy(policy):
    """Sort the attributes of a TLS policy, and judge it again: older reports have a name where the verdict belongs."""
    policy['reference_security_policy'] = policy_verdict(policy)
    attributes = policy['PolicyAttributeDescriptions']
    groups = {'protocols': {}, 'options': {}, 'ciphers': {}}
    for attribute in attributes:
        name, value = attribute['AttributeName'], attribute['AttributeValue']
        if name == 'Reference-Security-Policy':
            policy['reference_policy_name'] = value
        else:
            groups['protocols' if name in PROTOCOLS else 'options' if name in OPTIONS else 'ciphers'][name] = value
    if attributes:
        policy.update(groups)


def distinct(raw_policies):
    """Policies by name and content. Load balancers whose policies are equal in both share one entry."""
    policies = {}
    for policy in raw_policies:
        attributes = [(attribute.get('AttributeName'), attribute.get('AttributeValue'))
                      for attribute in policy.get('PolicyAttributeDescriptions') or []]
        content = json.dumps([policy.get('PolicyTypeName'), sorted(attributes, key=str)])
        known = policies.setdefault((policy['PolicyName'], content), {**policy, 'load_balancers': []})
        known['load_balancers'] = sorted({*known['load_balancers'], *policy['load_balancers']})
    return policies
