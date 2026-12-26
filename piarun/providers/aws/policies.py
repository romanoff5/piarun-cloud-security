"""Policies as AWS sends them."""


def normalize_policy_statements(document):
    """Make a policy's Statement a list.

    AWS also accepts a single statement object and returns it unchanged. Rules iterate
    a list, so without this a public single-statement policy would look clean.
    """
    if isinstance(document, dict) and isinstance(document.get('Statement'), dict):
        document['Statement'] = [document['Statement']]
    return document
