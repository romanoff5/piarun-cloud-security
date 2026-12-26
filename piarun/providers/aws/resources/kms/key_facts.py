"""What AWS says about one KMS key, and whether it is rotated."""
TEXTS = (('Description', 'description'), ('Origin', 'origin'), ('KeyManager', 'key_manager'))


def described(raw_key):
    """The facts of a key without its aliases and grants. What AWS did not say is None or 'unknown'."""
    key = {
        'id': raw_key.get('KeyId'),
        'name': raw_key.get('KeyId'),
        'arn': raw_key.get('KeyArn'),
        'policy': raw_key.get('policy'),
        'policy_collection_status': raw_key.get('policy_collection_status', 'unknown'),
        'rotation_enabled': None,
        'rotation_status': 'unknown',
        'rotation_period_days': None,
        'next_rotation_date': None,
    }
    metadata = metadata_of(raw_key)
    key['creation_date'] = metadata.get('CreationDate')
    state = metadata.get('KeyState')
    key['key_enabled'] = (state == 'Enabled') if state is not None else None
    key['key_state'] = state
    for source, target in TEXTS:
        value = metadata.get(source)
        key[target] = value.strip() or None if isinstance(value, str) else value

    key['key_usage'] = metadata.get('KeyUsage')
    key['key_spec'] = metadata.get('KeySpec', metadata.get('CustomerMasterKeySpec'))
    key['multi_region'] = metadata.get('MultiRegion')
    key['multi_region_key_type'] = (
        (metadata.get('MultiRegionConfiguration') or {}).get('MultiRegionKeyType')
    )
    return key


def metadata_of(raw_key):
    return (raw_key.get('metadata') or {}).get('KeyMetadata') or {}


async def add_rotation(key, facade, region):
    """Set how the key is rotated. AWS is asked only for a key whose rotation the customer can switch."""
    # Only symmetric encryption with AWS_KMS origin supports AWS-managed
    # automatic rotation. Do not mistake ineligible keys for rotated keys.
    eligible = (
        key['key_spec'] == 'SYMMETRIC_DEFAULT'
        and key['key_usage'] == 'ENCRYPT_DECRYPT'
        and key['origin'] == 'AWS_KMS'
    )
    known = all(key[name] is not None for name in ('origin', 'key_usage', 'key_spec'))
    if key['key_manager'] == 'AWS':
        key['rotation_enabled'] = True if eligible else None
        key['rotation_status'] = 'aws_managed' if eligible else 'not_supported'
    elif key['key_manager'] == 'CUSTOMER' and eligible:
        _add_answer(key, await facade.get_key_rotation_status(region, key['id']))
    elif key['key_manager'] == 'CUSTOMER' and known:
        key['rotation_status'] = 'not_supported'


def _add_answer(key, result):
    if isinstance(result, dict) and isinstance(result.get('KeyRotationEnabled'), bool):
        key['rotation_enabled'] = result['KeyRotationEnabled']
        key['rotation_status'] = 'enabled' if result['KeyRotationEnabled'] else 'disabled'
        key['rotation_period_days'] = result.get('RotationPeriodInDays')
        key['next_rotation_date'] = result.get('NextRotationDate')
    else:
        key['rotation_status'] = 'unavailable'
