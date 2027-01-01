"""A synthetic report with lists that need pages, and that are too large for one answer of the report server."""
from tests.pages import findings


REGIONS = {'eu-central-1': 2350, 'eu-west-1': 150, 'us-east-1': 0}
TYPE = 'services.sqs.regions.id.queues'
TOTAL = sum(REGIONS.values())
NEEDLE = 'only-the-last-queue-has-this'
HOSTILE = '<img src=x onerror="globalThis.findingInjected=true">'
PADDING = 'x' * 4000  # Together more than the 8 MiB of an answer.


def _queue(region, number):
    last = region == 'eu-west-1' and number == REGIONS[region] - 1
    return {'name': HOSTILE if number == 120 else f'queue {region} {number}', 'arn': f'arn:aws:sqs:{region}:000000000000:q-{number:05}',
            'notes': PADDING, 'details_collection_status': 'complete', 'deep': {'list': [0, False, NEEDLE if last else None]}}


def names():
    """(Region, key) of every queue in the order of the results."""
    return [(region, f'q-{number:05}') for region, total in REGIONS.items() for number in range(total)]


def results():
    made = findings.mixed_results()
    sqs = made['services']['sqs']
    sqs['regions'] = {region: {'queues': {f'q-{number:05}': _queue(region, number) for number in range(total)}}
                      for region, total in REGIONS.items()}
    sqs['queues_count'] = TOTAL
    items = [f'sqs.regions.{region}.queues.{key}' for region, key in names()]
    observations = [{'resource_path': path, 'outcome': 'insecure', 'observed_attributes': {'text': PADDING}} for path in items]
    sqs['findings'][findings.RULE] = findings._finding(
        'Cross-resource encryption', checked_items=TOTAL, flagged_items=TOTAL, items=items,
        evaluation_summary={'counts': {'insecure': TOTAL}, 'observations': observations})
    return made
