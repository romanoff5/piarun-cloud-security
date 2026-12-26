"""Clients of the SDK, and the count of the answers they get."""
from collections.abc import Callable
import logging
from typing import Any

from botocore.config import Config

from piarun.model import GLOBAL
from piarun.providers.aws.gaps import record_gap, report_failure, status_of_code
from piarun.providers.run_context import RunContext, get_current_run_context

CONNECT_SECONDS, READ_SECONDS, ATTEMPTS = 5, 30, 3
# With these codes AWS says that a setting does not exist. That is an answer and no failure.
ABSENT = {
    ('s3', 'GetPublicAccessBlock'): 'NoSuchPublicAccessBlockConfiguration',
    ('s3', 'GetBucketEncryption'): 'ServerSideEncryptionConfigurationNotFoundError',
    ('backup', 'GetBackupVaultAccessPolicy'): 'ResourceNotFoundException'}


def _outcome(service: str, operation: str, status: int, parsed: dict) -> str:
    error = parsed.get('Error')
    code = error.get('Code') if isinstance(error, dict) else None
    if code and code == ABSENT.get((service, operation)):
        return 'absent'
    if status in (401, 403):
        return 'denied'
    # S3 can send an error with status 200, so the status alone does not say that the request was successful.
    return 'success' if status < 300 and not code else status_of_code(code)


def _counter(run: RunContext, service: str, region: str | None) -> Callable[..., None]:
    """A handler of the SDK event after-call. The SDK sends it once for a request, after its own repetitions."""
    def count(**event):
        try:
            operation = event['event_name'].rpartition('.')[2]
            outcome = _outcome(service, operation, event['http_response'].status_code, event['parsed'])
            run.record_aws_api(service, region or GLOBAL, operation, outcome)
        except Exception as error:
            # An exception here would reach the collector as a failure of its request, which AWS has answered.
            logging.getLogger('scout').debug('An answer of %s was not counted (%s)', service, type(error).__name__)
    return count


def _new_client(service: str, session: Any, region: str | None, run: RunContext | None) -> Any:
    config = Config(connect_timeout=CONNECT_SECONDS, read_timeout=READ_SECONDS,
                    retries={'mode': 'standard', 'total_max_attempts': ATTEMPTS})
    place = {'region_name': region} if region else {}
    client = session.client(service, config=config, **place)
    if run is not None:
        client.meta.events.register('after-call', _counter(run, service, region))
    return client


def get_client(service: str, session: Any, region: str | None = None) -> Any:
    """The client of the run for a session, service and Region. None and a gap if it cannot be made."""
    run = get_current_run_context()

    def create():
        return _new_client(service, session, region, run)

    try:
        return run.get_cached_client(session, service, region, create) if run else create()
    except Exception as error:
        report_failure(f'No client for {service} in {region or "the default Region"}: {type(error).__name__}: {error}')
        record_gap('failed', service, 'ClientConstruction')
        return None
