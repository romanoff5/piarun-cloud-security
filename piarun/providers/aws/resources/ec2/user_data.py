"""What the report says about the user data of an instance: its kind, its size and masked secrets, never its text."""
from collections.abc import Callable
from typing import NamedTuple


class SecretDetector(NamedTuple):
    """Finds secrets in a text. `find` returns masked detections (type, line, preview), never the values."""

    version: str
    find: Callable[[str], list]


KINDS = (('#cloud-config', 'cloud-config'), ('#!', 'shell-script'), ('<powershell>', 'powershell'),
         ('content-type: multipart', 'mime-multipart'))
WITHOUT_FINDINGS = {'present': 'none', 'absent': 'no_user_data'}


def _format(text):
    first = text.lstrip()[:64]
    # The first two are case-sensitive in cloud-init.
    return next((kind for start, kind in KINDS
                 if (first if start.startswith('#') else first.lower()).startswith(start)), 'other')


def user_data_evidence(status, user_data, detector):
    """Text that is `undecodable` is searched too. Without a finding nothing is known about its secrets."""
    evidence = {'user_data_status': status, 'user_data_secrets': [],
                'user_data_size_bytes': None, 'user_data_line_count': None, 'user_data_format': None,
                'secret_detector_version': detector.version}
    if status == 'present' and isinstance(user_data, str):
        evidence['user_data_size_bytes'] = len(user_data.encode('utf-8'))
        evidence['user_data_line_count'] = len(user_data.splitlines())
        evidence['user_data_format'] = _format(user_data)
    elif status == 'present':
        status = evidence['user_data_status'] = 'undecodable'
    if isinstance(user_data, str):
        evidence['user_data_secrets'] = detector.find(user_data)
    evidence['user_data_secret_status'] = (
        'detected' if evidence['user_data_secrets'] else WITHOUT_FINDINGS.get(status, 'unknown'))
    return evidence
