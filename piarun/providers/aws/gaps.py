"""What could not be read: gaps with codes for the report, and messages for the user."""
import logging
import re
import sys
import traceback

from botocore.exceptions import ClientError

from piarun.providers.run_context import current_service, get_current_run_context, safe_collection_issue_code

DENIED_CODES = frozenset({
    'AccessDenied', 'AccessDeniedException', 'UnauthorizedOperation', 'AuthorizationError', 'AccessDeniedFault'})
UNSUPPORTED_CODES = frozenset({'UnsupportedOperation', 'UnknownOperationException', 'InvalidAction'})


class IncompleteList(list):
    """A list that says: not everything was read."""


def status_of_code(code: str | None) -> str:
    """What an error code of AWS means for the collection."""
    if code in DENIED_CODES:
        return 'denied'
    return 'unsupported' if code in UNSUPPORTED_CODES else 'failed'


def error_code(error: BaseException) -> str | None:
    """The code that AWS answered with, or None if the error is no answer of AWS."""
    if not isinstance(error, ClientError):
        return None
    return error.response.get('Error', {}).get('Code') or None


def region_or_none(value) -> str | None:
    """The value if a gap can hold it as its Region."""
    return value if isinstance(value, str) and re.fullmatch('[A-Za-z0-9-]{1,64}', value) else None


def record_gap(status: str, scope: str, reason: str, region: str | None = None) -> None:
    """Add a gap to the active run. Without a run there is no report that could need it."""
    run = get_current_run_context()
    if run is not None:
        # The run refuses other characters with an exception, and that would hide the failure that is recorded here.
        run.record_collection_issue(status, safe_collection_issue_code(scope), safe_collection_issue_code(reason),
                                    region_or_none(region))


def record_listing_failure(service: str, error: BaseException, operation: str, region: str | None = None) -> None:
    """The gap of a failure that the caller caught. The message of the error can name resources, so only its code is kept."""
    code = error_code(error)
    record_gap(status_of_code(code), service, operation + (code or 'Error'), region)


def record_incomplete(service: str, items: list, operation: str, region: str | None = None) -> None:
    """The gap of a service that uses a list of another one, if that list is incomplete."""
    if isinstance(items, IncompleteList):
        record_gap('partial', service, operation + 'Incomplete', region)


def report_failure(message: object) -> None:
    """Tell the user about a failure. The message stays on the computer of the user, so it may name the resource."""
    logging.getLogger('scout').error('%s', message)
    run = get_current_run_context()
    if run is None:
        return
    error = sys.exception()
    frames = traceback.extract_tb(error.__traceback__) if error else []
    run.errors.append({
        'service': current_service.get(),
        'file': frames[-1].filename if frames else None,
        'line': frames[-1].lineno if frames else None,
        'exception': str(message),
        'traceback': ''.join(traceback.format_exception(error)) if error else '',
        'additional_details': None})
