"""The data of a provider as an inventory. Field names of a report are left to piarun.contracts."""
from piarun.contracts import from_schema_1, to_schema_1
from piarun.model import Place, Results, Run
from ScoutSuite.output.result_encoder import ScoutResultEncoder


NO_RUN = Run('', '', '')  # The report gets time, version and ruleset from the scanner.
NOT_COLLECTED = ('findings', 'filters')


def plain_services(provider):
    """The collected services as a saved report has them, so that a scan and its saved report are judged alike."""
    return ScoutResultEncoder.to_dict({
        service: data and {field: value for field, value in data.items() if field not in NOT_COLLECTED}
        for service, data in provider.services.items()})


def read_collected(provider, services, issues):
    """(account, inventory with the gaps that the issues name)."""
    account = Place(provider.provider_code, str(provider.account_id or ''), partition=getattr(provider, 'partition', None))
    report = to_schema_1(Results(account, NO_RUN))
    report.update(services=services, collection_status={**report['collection_status'], 'issues': issues})
    results = from_schema_1(report).results
    return results.account, results.inventory
