"""Names of tags whose value must not enter a report, because people store secrets in tags."""


_SENSITIVE = frozenset({
    'accesstoken', 'apikey', 'authorization', 'clientsecret', 'connectionstring', 'credential',
    'credentials', 'password', 'privatekey', 'refreshtoken', 'secret', 'sharedaccesssignature',
    'storageaccountkey', 'token',
})

_CREDENTIAL_SUFFIXES = (
    'accesskey', 'accesstoken', 'accountkey', 'apikey', 'clientsecret', 'connectionstring', 'password',
    'privatekey', 'refreshtoken', 'sessiontoken', 'sharedaccesssignature',
)


def is_sensitive(name: str) -> bool:
    """True for a tag that is named like a secret, whatever its case and punctuation."""
    normalized = ''.join(char for char in name.casefold() if char.isalnum())
    return normalized == 'sas' or normalized in _SENSITIVE or normalized.endswith(_CREDENTIAL_SUFFIXES)
