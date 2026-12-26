"""Evidence about Bedrock: agents and the logging of calls."""
from ScoutSuite.core.evidence.states import by_rule_file


# Two rule files share this policy, so each file is bound to its collection and field.
FILES = {
    'bedrock-invocation-logging-review.json': (None, 'invocation_logging_review'),
    'bedrock-agent-no-explicit-guardrail-review.json': ('agents', 'no_explicit_guardrail_review'),
}


def _classify_bedrock_review(resource, field):
    if not isinstance(resource, dict):
        return 'unknown'
    logging = field == 'invocation_logging_review'
    if resource.get('logging_verified' if logging else 'detail_verified') is not True:
        return 'unknown'
    if resource.get(field) is True:
        return 'insecure'
    if not logging:
        guardrail = resource.get('guardrail_identifier')
        # Explicit attachment, not validated runtime effectiveness.
        return 'secure' if isinstance(guardrail, str) and guardrail else 'unknown'
    config = resource.get('logging_config')
    if isinstance(config, dict) and any(config.get(k) is True for k in (
            'text_enabled', 'image_enabled', 'embedding_enabled', 'audio_enabled', 'video_enabled')):
        return 'secure'
    return 'unknown'


def _bedrock_classifier(rule):
    return by_rule_file(rule, 'bedrock', FILES, _classify_bedrock_review)


POLICIES = {}
# The classifier depends on the rule file or its arguments.
BOUND = {
    'bedrock-m10-r-v1': _bedrock_classifier,
}
