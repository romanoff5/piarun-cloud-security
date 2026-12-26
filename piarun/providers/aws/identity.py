"""ARNs, and the account and partition of a session."""
from typing import Any


def format_arn(partition: str, service: str, region: str, account_id: str, resource: str) -> str:
    """The ARN of a resource. The parts are used as they are; Region and account can be empty.

    resource: the whole last part, such as `volume/vol-1` or `topic`.
    """
    return f'arn:{partition}:{service}:{region}:{account_id}:{resource}'


def get_caller_identity(session: Any) -> dict:
    """Ask AWS whose credentials the session has."""
    return session.client('sts').get_caller_identity()


def _part_of_identity(session: Any, place: int) -> str:
    return get_caller_identity(session)['Arn'].split(':')[place]


def get_partition_name(session: Any) -> str:
    """The partition of the account, such as aws or aws-cn. Sends one request."""
    return _part_of_identity(session, 1)


def get_aws_account_id(session: Any) -> str:
    """The number of the account. Sends one request."""
    return _part_of_identity(session, 4)
