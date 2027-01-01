"""An Azure assessment by the independent route, from selection to the files of its report. Nothing selects it by default."""
import dataclasses
import json
from pathlib import Path

from piarun.contracts.azure import read_tenant_report, write_tenant_report
from piarun.contracts.payload import read_exceptions as read_entries
from piarun.model import GapStatus, Place, Run
from piarun.providers.azure import PUBLIC, AzureCredential, AzureHttpTransport, AzureOperations, select_subscriptions
from piarun.providers.contract import Selection
from piarun.report.azure import AzurePage
from piarun.scan.azure import AssessmentRequest, assess_azure
from piarun.scan.azure.catalogue import ENTRA
from piarun.scan.azure.exceptions import check_entries, with_exceptions
from piarun.scan.azure.profile_objects import NOT_COLLECTED
from piarun.scan.azure.profile_report import with_profile
from piarun.scan.azure.replay import replay, replayed_report
from piarun.scan.azure.rule_profile import check_profile
from piarun.scan.azure.tenant_report import tenant_report
from piarun.scan.azure.tenant_view import TenantView
from ScoutSuite.bridge.azure_files import staged
from ScoutSuite.bridge.azure_identity import legacy_alias
from ScoutSuite.output import utils


SUFFIXES = {'json': 'js', 'sqlite': 'db'}
NO_SIGN_IN = frozenset({'authentication_failed', 'authentication_denied', 'credential_unavailable',
                        'managed_identity_environment_unsupported', 'cli_event_loop_unsupported'})


class SignInFailed(Exception):
    """No subscription could be asked for, because Azure gave or accepted no token. Its text is a stable code."""


class OtherProfile(Exception):
    """The saved report has the findings of another rule profile, or of the baseline."""


@dataclasses.dataclass(frozen=True)
class ReportFiles:
    """Where a report is. Its name differs from that of the earlier route, so that neither replaces the other's files."""

    name: str
    folder: str
    result_format: str = 'json'

    @property
    def results(self):
        return Path(utils.get_filename('RESULTS', self.name, self.folder, file_extension=SUFFIXES[self.result_format])[0])

    @property
    def exceptions(self):
        return Path(utils.get_filename('EXCEPTIONS', self.name, self.folder)[0])

    @property
    def page(self):
        return Path(utils.get_filename('REPORT', self.name, self.folder)[0])

    def existing(self):
        return [path for path in (self.results, self.exceptions, self.page) if path.exists()]


@dataclasses.dataclass(frozen=True)
class Made:
    """A report, and the scopes that it was made from."""

    report: object
    scopes: tuple


async def assess(source, wanted, request, transport=AzureHttpTransport, profile=None):
    """Read the selected subscriptions and their tenant. wanted: a SubscriptionScope. request: an AssessmentRequest.

    profile: a RuleProfile whose rules take the place of the baseline.
    """
    dependencies = source.dependencies
    credential = AzureCredential(source.credential, factory=dependencies.credential_factory)
    async with AzureOperations(credential, transport(), dependencies.limits, sleep=dependencies.sleep) as operations:
        selected = await select_subscriptions(operations, wanted)
    _check_sign_in(selected)
    if profile is not None:
        names = [account.subscription_id for account in selected.accounts]
        request = dataclasses.replace(request, rules=profile.rules(request.run.time, names))
    assessment = await assess_azure(source, selected, request)
    tenant = Place('azure', wanted.tenant_id, partition=PUBLIC.name)
    report = tenant_report(assessment, tenant, request.run)
    return Made(with_profile(report, assessment.scopes, profile), assessment.scopes)


def _check_sign_in(selected):
    """One answer of another kind shows that a token was accepted. Then the report says what is missing."""
    reasons = sorted({gap.reason for gap in selected.gaps})
    if reasons and not selected.observations and NO_SIGN_IN.issuperset(reasons):
        raise SignInFailed(', '.join(reasons))


def read_nothing(made):
    """Evidence is missing, and no object of a subscription was read. If only Entra ID was asked for, no object of it.

    Role definitions do not count, because Azure has the same built-in ones in every subscription.
    """
    scopes = [scope for scope in made.scopes if ENTRA not in scope.services] or made.scopes
    failed = any(gap.status is not GapStatus.UNSUPPORTED and gap.reason != NOT_COLLECTED
                 for gap in made.report.results.inventory.gaps)
    objects = (resource for scope in scopes for resource in scope.inventory.resources)
    return failed and all(resource.ref.kind == 'role_definition' for resource in objects)


def assess_again(files, version, given=None, replace=False):
    """The present rules over the saved evidence. Opens no connection and asks for no credential.

    given: a rule profile instead of the one in the report. Only with replace may it differ.
    """
    payload = read_tenant_report(files.results)
    saved = payload['azure_details'].get('rule_profile')
    saved = None if saved is None else check_profile(saved)
    if given not in (None, saved) and not replace:
        raise OtherProfile
    if (profile := given or saved) is None:
        replayed = replay(payload, version)
    else:
        scopes = (scope['id'] for scope in payload['azure_details']['scopes'])
        rules = profile.rules(payload['last_run']['time'], scopes)
        replayed = replay(payload, version, rules)
    return Made(with_profile(replayed_report(replayed), replayed.scopes, profile), replayed.scopes)


def read_exceptions(path):
    """The entries of an exception file, in the format of every earlier report."""
    return check_entries(read_entries(Path(path)))


def save(made, files, entries=None):
    """Write the files and return the report. entries: None leaves an existing exception file as it is.

    All files take their places together. If one cannot be written, the earlier ones stay as they were.
    """
    view = TenantView(made.report.results.account)
    report = made.report if entries is None else with_exceptions(made.report, entries, legacy_alias(made.scopes, view))
    with staged(files.page.parent) as folder:
        new = dataclasses.replace(files, folder=str(folder))
        new.results.parent.mkdir()
        write_tenant_report(new.results, report)
        if entries is not None or not files.exceptions.exists():
            _write_exceptions(new, entries or {})
        AzurePage(new.name, report.details).write(report.results, folder)
    return report


def _write_exceptions(files, entries):
    _, first_line = utils.get_filename('EXCEPTIONS', files.name, files.folder)
    text = json.dumps(entries, separators=(',', ': '), sort_keys=True, allow_nan=False)
    files.exceptions.write_text(f'{first_line}\n{text}\n', encoding='utf-8', newline='\n')


def request_of(tenant_id, services, time, version, parallel):
    return AssessmentRequest(tenant_id, Selection(frozenset(services)), Run(time, version, 'piarun-azure'), parallel=parallel)
