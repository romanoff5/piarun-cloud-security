"""The name of a finding for the receiver. It is the same in every scan of the account."""
from __future__ import annotations

import hashlib
import json


def external_id(provider: str, account: str, rule: str) -> str:
    text = json.dumps([provider, account, rule], ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()
