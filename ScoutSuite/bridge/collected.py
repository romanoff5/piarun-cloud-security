"""The data of a provider as an inventory. Field names of a report are left to piarun.contracts."""
from piarun.contracts import from_schema_1, to_schema_1
from piarun.contracts.plain import plain
from piarun.model import Place, Results, Run
from ScoutSuite.core.run_context import get_current_run_context


NO_RUN = Run('', '', '')  # The report gets time, version and ruleset from the scanner.
NOT_COLLECTED = ('findings', 'filters')


UNREADABLE = 'UnreadableValue'  # Reason of a gap: the SDK gave an object that shows no fields.


def as_data(services):
    """The services as a saved report has them. An object that shows nothing becomes {} and a gap of its service.

    Without a scan that could note the gap, such an object is an error."""
    context = get_current_run_context()
    unreadable = None if context is None else []
    data = plain(services, unreadable)
    for service in sorted({place.partition('.')[0] for place in unreadable or ()}):
        context.record_collection_issue('partial', service, UNREADABLE)
    return data


def plain_services(provider):
    """What was collected, without what rules have added, so that a scan and its saved report are judged alike."""
    return as_data({service: data and {field: value for field, value in data.items() if field not in NOT_COLLECTED}
                    for service, data in provider.services.items()})


def read_collected(provider, services, issues):
    """(account, inventory with the gaps that the issues name)."""
    account = Place(provider.provider_code, str(provider.account_id or ''), partition=getattr(provider, 'partition', None))
    report = to_schema_1(Results(account, NO_RUN))
    report.update(services=services, collection_status={**report['collection_status'], 'issues': issues})
    results = from_schema_1(report).results
    return results.account, results.inventory
