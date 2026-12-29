"""The verdicts on the TLS policies of Classic Load Balancers."""
from piarun.providers.aws.resources.elb.tls_policies import describe_tls_policy


def describe_tls_policies(region):
    for policy in region['elb_policies'].values():
        if policy['PolicyTypeName'] == 'SSLNegotiationPolicyType':
            describe_tls_policy(policy)
