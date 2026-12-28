"""How facades tell that a detail of a resource could not be read."""
from contextlib import contextmanager
import logging

from piarun.providers.aws import report_failure


def report_unless_gone(subject: str, error: Exception, *gone: str) -> None:
    """A message, or only a warning if the resource was deleted meanwhile.

    gone: texts in the error that say so.
    """
    message = f'Failed to read {subject}: {type(error).__name__}: {error}'
    if any(text in str(error) for text in gone):
        logging.getLogger('scout').warning('%s', message)
    else:
        report_failure(message)


@contextmanager
def failure_reported(subject: str, *gone: str):
    """Report an error of the block in the same way, and go on after the block."""
    try:
        yield
    except Exception as error:
        report_unless_gone(subject, error, *gone)
