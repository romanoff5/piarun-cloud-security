"""Identifiers for resources that have only a name."""
import hashlib


def get_non_provider_id(name: str) -> str:
    """An identifier made from a name. It never changes, because exceptions of customers contain it."""
    # The digest protects nothing. Saying so lets it work where a policy of the system forbids SHA-1 for protection.
    return 'scoutid-' + hashlib.sha1(name.encode('utf-8'), usedforsecurity=False).hexdigest()
