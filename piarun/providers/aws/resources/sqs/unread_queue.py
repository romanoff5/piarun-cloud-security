"""A queue whose attributes AWS did not return."""
from piarun.providers.aws import format_arn, get_non_provider_id


def known_from_the_url(partition, region, queue_url):
    """A queue whose attributes AWS did not return. Its URL ends with the account and the name."""
    *_, account, name = ['', *queue_url.split('/')]
    arn = format_arn(partition, 'sqs', region, account, name) if account.isdecimal() else None
    return get_non_provider_id(name), {
        'arn': arn, 'name': name, 'QueueUrl': queue_url,
        'kms_master_key_id': None, 'sqs_managed_sse_enabled': None, 'CreatedTimestamp': None, 'Policy': None,
        'details_collection_status': 'failed'}
