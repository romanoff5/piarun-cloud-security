"""Synthetic AWS reports that together have content on each page of a resource type."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from piarun.providers.aws.catalogue import services as known_services
from piarun.providers.aws.catalogue.menu import menu
from tests.collection.record import ONE_RULE
from tests.contract import adapter_current as scanner
from tests.contract.accounts import messaging
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import denied
from tests.pages.account import PagesAccount


# Pages that no scan can fill today. A reason here is a fault of the scanner or of the menu, and not of the synthetic account.
NEVER = 'the resources are stored under another path than the one in the menu'
EMPTY = {
    'services.directconnect.connections': NEVER,
    'services.ecr.regions.id.images': NEVER,
    'services.efs.regions.id.file_systems': NEVER,  # Hidden in the menu.
}


def generated(folder, services, **options):
    ruleset = folder / 'one-rule.json'  # Pages of resources do not depend on rules, and all of them take long.
    ruleset.write_text(ONE_RULE, encoding='utf-8')
    return scanner.scan_aws(PagesAccount(), services, folder, ruleset=str(ruleset), **options)


def _written(folder, services, options):
    folder.mkdir()
    generated(folder, services or list(known_services()), **options)
    return next(folder.glob('*.html'))


def written(folder, scans):
    """{name: file of a report}, made at the same time. scans: {name: (services or None for all, options)}."""
    with ProcessPoolExecutor(len(scans)) as executor:
        work = {name: executor.submit(_written, folder / name, *scan) for name, scan in scans.items()}
        return {name: report.result() for name, report in work.items()}


def refused(folder):
    """Queues and topics whose names AWS gives, but neither their attributes nor their subscriptions."""
    names = ('sqs:GetQueueAttributes', 'sns:GetTopicAttributes', 'sns:ListSubscriptions')
    return scanner.scan_aws(SyntheticAccount({**messaging.bad(), **{name: denied() for name in names}}), ['sqs', 'sns'], folder)


def paths():
    """The path of every resource type in the menu. "id" in it stands for any name."""
    return [entry['path'] for group in menu().values() for name, service in group.items() if name != 'summaries'
            for table in service.values() if isinstance(table, dict) for entry in table.values()]


def first(data, names):
    """Names of the first resource behind a path, or None if there is none."""
    if not names:
        return []
    for name in (sorted(data) if names[0] == 'id' else names[:1]):
        below = data.get(name) if isinstance(data, dict) else None
        if isinstance(below, dict) and below and (rest := first(below, names[1:])) is not None:
            return [name, *rest]
    return None


# Domains behind a firewall service need a question to public name servers, which no test may ask. This saved report has them.
SAVED = Path(__file__).parents[1] / 'appearance/results.json'
SCANS = {
    'generated': lambda folder: generated(folder, list(known_services())),
    'domains': lambda folder: generated(folder, ['route53'], regions=['us-east-1']),  # The only Region with registered domains.
}


def results_of_all(folder: Path):
    """{name: results} of every report. The scans write theirs into folders of these names below the given one."""
    results = {'saved': json.loads(SAVED.read_text(encoding='utf-8'))}
    for name, scan in SCANS.items():
        target = folder / name
        target.mkdir()
        results[name] = scan(target).results()
    return results
