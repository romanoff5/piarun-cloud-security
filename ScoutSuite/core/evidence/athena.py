"""Evidence about work groups of Athena."""
from ScoutSuite.core.evidence.states import _classify_p2


def classify_p2_athena_enforcement(resource):
    return _classify_p2(resource, 'enforcement_status',
                        ('not_enforced',), ('enforced',), ('not_applicable',))


def classify_p2_athena_kms(resource):
    return _classify_p2(resource, 'query_result_kms_status',
                        ('kms_not_enforced',), ('kms_enforced',), ('not_applicable',))


POLICIES = {
    'p2-athena-workgroup-enforcement-v1': classify_p2_athena_enforcement,
    'p2-athena-workgroup-kms-v1': classify_p2_athena_kms,
}
