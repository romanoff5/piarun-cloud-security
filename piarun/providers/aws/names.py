"""Names and fields that resources get from the answers of AWS."""
from collections.abc import Iterable

ec2_classic = 'EC2-Classic'  # The place of resources without a VPC. Collectors import it under this name.


def get_name(source: dict, target: dict, default_key: str) -> str:
    """Set and return the name of a resource: its last tag `Name` with a value, or the field `default_key`."""
    names = [tag['Value'] for tag in source.get('Tags') or [] if tag.get('Key') == 'Name' and tag.get('Value')]
    target['name'] = names[-1] if names else source[default_key]
    return target['name']


def get_keys(source: dict, target: dict, keys: Iterable[str]) -> None:
    """Copy fields. One that AWS left out is None, so that every resource has all of them."""
    target.update({key: source.get(key) for key in keys})
