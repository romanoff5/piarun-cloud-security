"""Evidence about VPCs."""
from ScoutSuite.core.evidence.states import _p4a_state


def classify_p4a_default_vpc(resource):
    return _p4a_state(resource, 'default_vpc_gateway_status',
                       ('unused_candidate',), ('in_use',), ('not_applicable',))


POLICIES = {
    'p4a-default-vpc-igw-v1': classify_p4a_default_vpc,
}
