"""How CloudFront talks to the origins of a distribution."""


def origin_protocol_policies(origins):
    """Protocol policies of the custom origins; None when the origin list was not returned."""
    items = origins.get('Items') if isinstance(origins, dict) else None
    if not isinstance(items, list):
        return None
    custom = [item['CustomOriginConfig'] for item in items if item.get('CustomOriginConfig')]
    return sorted({config.get('OriginProtocolPolicy') or 'unknown' for config in custom})
