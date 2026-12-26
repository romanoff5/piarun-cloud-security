"""Used by the frozen providers through providers/utils.py. AWS modules use the base in piarun."""
from ScoutSuite.core.console import print_exception


def is_throttled(exception):
    """
    Determines whether the exception is due to API throttling.

    :param exception:                           Exception raised
    :return:                            True if it's a throttling exception else False
    """
    # taken from botocore.retries.standard.ThrottledRetryableChecker
    throttled_errors = [
        'Throttling',
        'ThrottlingException',
        'ThrottledException',
        'RequestThrottledException',
        'TooManyRequestsException',
        'ProvisionedThroughputExceededException',
        'TransactionInProgressException',
        'RequestLimitExceeded',
        'BandwidthLimitExceeded',
        'LimitExceededException',
        'RequestThrottled',
        'SlowDown',
        'PriorRequestNotComplete',
        'EC2ThrottledException',
    ]

    try:
        throttled = (hasattr(exception, "response")
                     and exception.response
                     and "Error" in exception.response
                     and exception.response["Error"]["Code"] in throttled_errors) \
                    or \
                    any(error in str(exception) for error in throttled_errors)
        return throttled
    except Exception as e:
        print_exception(f'Unable to validate exception {exception} for AWS throttling: {e}')
        return False
