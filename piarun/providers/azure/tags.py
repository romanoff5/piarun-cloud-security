"""Names of tags whose value must not enter a report, because people store secrets in tags."""


_SENSITIVE = frozenset({
    'accesstoken', 'apikey', 'authorization', 'clientsecret', 'connectionstring', 'credential',
    'credentials', 'password', 'privatekey', 'refreshtoken', 'sas', 'secret', 'sharedaccesssignature',
    'storageaccountkey', 'token',
})

_CREDENTIAL_SUFFIXES = (
    'accesskey', 'accesstoken', 'accountkey', 'apikey', 'clientsecret', 'connectionstring', 'password',
    'privatekey', 'refreshtoken', 'sastoken', 'sessiontoken', 'sharedaccesssignature',
)


def is_sensitive(name: str) -> bool:
    """Match known credential labels, keeping metadata such as rotation dates and expiry settings."""
    label = ''.join(char for char in name.casefold() if char.isalnum())
    credential = label.removesuffix('value')
    return credential in _SENSITIVE or credential.endswith(_CREDENTIAL_SUFFIXES)
