"""Evidence about Bedrock: agents and the logging of calls."""
# Two rule files share this policy, so each file is bound to its collection and field.
FILES = {
    'bedrock-invocation-logging-review.json': (None, 'invocation_logging_review'),
    'bedrock-agent-no-explicit-guardrail-review.json': ('agents', 'no_explicit_guardrail_review'),
}
POLICIES = {}
BOUND = {}
