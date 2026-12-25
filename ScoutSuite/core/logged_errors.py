"""A collector that only logs an error returns less than the account holds. That is a gap of its service."""


def record_logged_errors(provider, context):
    """Record a gap for every service that logged an error while it was collected and left no other gap."""
    aliases = getattr(provider, 'COLLECTION_SCOPE_ALIASES', {})
    explained = {aliases.get(issue['scope'], issue['scope']) for issue in context.collection_issues}
    for service in sorted({error['service'] for error in context.errors if error.get('service')} - explained):
        context.record_collection_issue('partial', service, 'UnclassifiedError')
