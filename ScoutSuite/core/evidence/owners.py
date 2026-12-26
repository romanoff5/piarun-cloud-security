"""The services that own evidence policies, and what they say about them. Every policy has one owner.

A module can have these tables. POLICIES: {policy: classifier of a resource}. BOUND: {policy: function that makes the classifier
for a rule}. AROUND: {policy: last name in the path of its rule, if the classifier needs the object around it}. CLAIMS: {policy:
what a finding claims}; without an entry it is an observed configuration. FACTS: attributes of a resource that a report may show.
"""
import functools

from ScoutSuite.core.evidence import (
    accessanalyzer, acm, athena, awslambda, backup, bedrock, cloudtrail, cloudwatch, ec2, ecr, ecs, efs, eks, elb,
    elbv2, glue, guardduty, iam, identitycenter, inspector2, kms, macie, networkfirewall, organizations, rds, s3,
    secretsmanager, securityhub, ssm, vpc, wafv2)


SERVICES = {module.__name__.rsplit('.', 1)[-1]: module for module in (
    accessanalyzer, acm, athena, awslambda, backup, bedrock, cloudtrail, cloudwatch, ec2, ecr, ecs, efs, eks, elb,
    elbv2, glue, guardduty, iam, identitycenter, inspector2, kms, macie, networkfirewall, organizations, rds, s3,
    secretsmanager, securityhub, ssm, vpc, wafv2)}


def merged(*tables):
    """{policy: value} of these tables of all services. A policy with two owners is an error."""
    found = {}
    for service, module in SERVICES.items():
        for policy, value in ((policy, value) for table in tables for policy, value in getattr(module, table, {}).items()):
            if policy in found:
                raise ValueError(f'The evidence policy {policy} has two owners, one of them is {service}')
            found[policy] = value
    return found


AROUND, CLAIMS = merged('AROUND'), merged('CLAIMS')
FACTS = {service: module.FACTS for service, module in SERVICES.items() if hasattr(module, 'FACTS')}


@functools.cache
def _owners():
    merged('POLICIES', 'BOUND')
    return {policy: module for module in SERVICES.values() for policy in (*module.POLICIES, *getattr(module, 'BOUND', ()))}


def owner_of(policy):
    """The module of the service that owns a policy, or None."""
    return _owners().get(policy)
