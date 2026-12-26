"""Evidence about the Glue catalog."""
from ScoutSuite.core.evidence.states import _classify_p2


def classify_p2_glue_catalog(resource):
    return _classify_p2(resource, 'catalog_encryption_status',
                        ('kms_not_configured',), ('kms_configured',), ('not_applicable',))


def classify_p2_glue_password(resource):
    return _classify_p2(resource, 'connection_password_status',
                        ('unencrypted_response',), ('encrypted_response',),
                        ('not_applicable',))


POLICIES = {
    'p2-glue-catalog-kms-v1': classify_p2_glue_catalog,
    'p2-glue-password-response-v1': classify_p2_glue_password,
}
