"""Names of tags whose value must not enter a report, because people store secrets in tags."""


_SENSITIVE = frozenset({
    'accesstoken', 'apikey', 'authorization', 'clientsecret', 'connectionstring', 'credential',
    'credentials', 'password', 'privatekey', 'refreshtoken', 'secret', 'sharedaccesssignature',
    'storageaccountkey', 'token',
})


def is_sensitive(name: str) -> bool:
    """True for a tag that is named like a secret, whatever its case and punctuation."""
    return ''.join(char for char in name.lower() if char.isalnum()) in _SENSITIVE
