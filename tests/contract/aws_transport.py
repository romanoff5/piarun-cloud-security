"""Connects a synthetic account with the AWS SDK, in place of the network.

Everything above the network is the real SDK: checks of the request, event handlers, decoding, and classes of errors.
"""
import contextlib
import functools
import threading
from types import SimpleNamespace
from unittest.mock import patch

from botocore.client import BaseClient
from botocore.exceptions import ClientError
from botocore.loaders import create_loader


shared_loader = functools.cache(create_loader)  # Reading the service models takes most of the time of a scan.


@contextlib.contextmanager
def connected(account):
    """Let every client of the SDK talk to the account."""
    call, current = BaseClient._make_api_call, threading.local()

    def remember(client, operation, parameters):
        current.parameters = parameters
        return call(client, operation, parameters)

    def respond(client, operation, request, context):
        try:
            answer = account.answer(client.meta.service_model, operation.name, current.parameters)
        except ClientError as problem:
            answer = problem.response
        metadata = {'HTTPStatusCode': 200, **answer.get('ResponseMetadata', {})}
        reply = SimpleNamespace(status_code=metadata['HTTPStatusCode'], raw=None, headers={})
        return reply, {**answer, 'ResponseMetadata': metadata}

    with patch.object(BaseClient, '_make_api_call', remember), patch.object(BaseClient, '_make_request', respond), \
            patch('botocore.session.create_loader', shared_loader):
        yield
