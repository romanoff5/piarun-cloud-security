"""Opt-in command for Azure: the earlier route, or the independent one with --adapter piarun.

    python -m ScoutSuite.bridge.azure_cli --adapter piarun --service-principal --tenant ID ... --subscriptions ID
    python -m ScoutSuite.bridge.azure_cli --adapter piarun --rule-profile FILE ...
    python -m ScoutSuite.bridge.azure_cli --cli                   the earlier route, unchanged

The flags are those of "scout azure". A flag that the independent route does not support ends the command, because to ignore
it would assess something else than was asked for. To go back, leave --adapter out. No installed command uses this module.
"""
import argparse
import asyncio
import datetime
import getpass
from pathlib import Path
import sys

from piarun.contracts import SchemaError
from piarun.model import GapStatus
from piarun.providers.azure import AzureError, AzureHttpTransport, CredentialMode, CredentialOptions, SubscriptionScope
from piarun.providers.azure.collectors.provider import CollectorDependencies, CollectorOptions
from piarun.scan.azure import AZURE_CATALOG, AzureSource
from piarun.scan.azure.profile_objects import NOT_ASSESSED, NOT_COLLECTED
from piarun.scan.azure.rule_profile import load_profile
from ScoutSuite import DEFAULT_REPORT_DIRECTORY, __version__
from ScoutSuite.bridge import azure_report
from ScoutSuite.core import cli_parser, console


COMPATIBILITY, INDEPENDENT = 'compatibility', 'piarun'
AUTHENTICATION, PREPARATION, COLLECTION, REPORT, INTERRUPTED, ERRORS, INCOMPLETE = 101, 102, 104, 109, 130, 200, 201
UNSUPPORTED = {'user_account': False, 'user_account_browser': False, 'username': None, 'password': None, 'update': False,
               'ruleset': 'default.json', 'database_name': None, 'max_rate': None, 'timestamp': False,
               'host_ip': '127.0.0.1', 'host_port': 8000}
NOT_LOCAL = ('services', 'skipped_services', 'subscription_ids', 'all_subscriptions', 'client_id', 'client_secret')


class Refused(Exception):
    """Ends the command with an exit code of docs/pci/EXTERNAL-CONTRACTS.md."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def main(arguments=None, dependencies=CollectorDependencies(), transport=AzureHttpTransport):
    """dependencies, transport: replaced by strict fixtures offline."""
    chooser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    chooser.add_argument('--adapter', choices=(COMPATIBILITY, INDEPENDENT), default=COMPATIBILITY)
    chooser.add_argument('--rule-profile', metavar='FILE')
    chosen, rest = chooser.parse_known_args(sys.argv[1:] if arguments is None else arguments)
    if chosen.adapter == COMPATIBILITY:
        if chosen.rule_profile is not None:
            chooser.error(f'--rule-profile needs --adapter {INDEPENDENT}')
        return _earlier_route(rest)
    parser = cli_parser.ScoutSuiteArgumentParser().parser
    args = parser.parse_args(['azure', *rest])
    if problem := _unusable(args):
        parser.error(problem)
    args.rule_profile = chosen.rule_profile
    console.set_logger_configuration(args.debug, args.quiet, args.log_file)
    try:
        return _run(args, dependencies, transport)
    except Refused as error:
        console.print_error(str(error))
        return error.code
    except KeyboardInterrupt:
        console.print_info('Interrupted before the report was complete')
        return INTERRUPTED


def _unusable(args):
    """Why the arguments cannot be used, or None. To ignore one would assess something else than was asked for."""
    if refused := [name for name, usual in UNSUPPORTED.items() if getattr(args, name) != usual]:
        return f'not available with --adapter {INDEPENDENT}: {", ".join(refused)}'
    if args.fetch_local and (refused := [name for name in NOT_LOCAL if getattr(args, name)]):
        return f'not available with --local: {", ".join(refused)}'
    if unknown := {*(args.services or ()), *(args.skipped_services or ())} - AZURE_CATALOG.services:
        return f'unknown services: {", ".join(sorted(unknown))}; --list-services shows the known ones'
    return None if _services(args) else 'no service is left to assess'


def _services(args):
    return set(args.services or AZURE_CATALOG.services) - set(args.skipped_services or ())


def _earlier_route(arguments):
    """The usual command line, with the same parser, exit codes and files as "scout azure"."""
    from ScoutSuite import __main__ as scanner
    before = sys.argv
    sys.argv = ['scout', 'azure', *arguments]
    try:
        return scanner.run_from_cli()
    finally:
        sys.argv = before


def _run(args, dependencies, transport):
    if args.list_services:
        console.print_info(f'The available services are: "{", ".join(sorted(AZURE_CATALOG.services))}"')
        return 0
    profile = None if args.rule_profile is None else _guarded(
        PREPARATION, 'The rule profile cannot be used', load_profile, Path(args.rule_profile))
    made, files, entries = _again(args, profile) if args.fetch_local else _now(args, profile, dependencies, transport)
    report = _guarded(REPORT, 'The report could not be written', azure_report.save, made, files, entries)
    console.print_info(f'Created {files.page}')
    return _outcome(report, args.strict_completeness)


def _again(args, profile):
    if not (args.report_name or args.tenant_id):
        raise Refused(PREPARATION, '--local needs --report-name or --tenant to find the report')
    files = _files(args, args.report_name or f'azure-tenant-{args.tenant_id}-piarun')
    stored = files.exceptions if files.exceptions.exists() else None
    entries = _entries(args.exceptions or stored)
    if args.exceptions and stored and not args.force_write and _entries(stored) not in ({}, entries):
        raise Refused(PREPARATION, f'{stored} has other exceptions; use --force to replace them')
    made = _guarded(COLLECTION, 'The saved report cannot be used', azure_report.assess_again, files, __version__,
                    profile, args.force_write)
    return made, files, entries


def _now(args, profile, dependencies, transport):
    options = CollectorOptions(AZURE_CATALOG, profile.optional_reads if profile else frozenset())
    source, wanted = _guarded(AUTHENTICATION, 'Authentication or selection is not usable', _identity, args, options,
                              dependencies)
    files = _files(args, args.report_name or f'azure-tenant-{wanted.tenant_id}-piarun')
    if not args.force_write and (existing := files.existing()):
        raise Refused(PREPARATION, f'{existing[0]} exists; use --force or another --report-name')
    entries = _entries(args.exceptions)
    made = _guarded(COLLECTION, 'Collection failed', _collect, args, profile, source, wanted, transport)
    if (files.results.exists() or files.page.exists()) and azure_report.read_nothing(made):
        raise Refused(COLLECTION, 'No object of a subscription could be read, so the earlier report is kept; '
                                  'use another --report-name to write the gaps')
    return made, files, entries


def _guarded(code, message, action, *arguments):
    """The stable code or the type of an error. Its text can hold sensitive values of an answer."""
    try:
        return action(*arguments)
    except azure_report.SignInFailed as error:
        raise Refused(AUTHENTICATION, f'Authentication failed: {error}') from None
    except azure_report.OtherProfile:
        raise Refused(PREPARATION, 'The saved report was made with other rules; use --force to replace its findings') from None
    except (AzureError, SchemaError) as error:
        raise Refused(code, f'{message}: {error}') from None
    except Exception as error:
        raise Refused(code, f'{message}: {type(error).__name__}') from None


def _files(args, name):
    return azure_report.ReportFiles(name.replace('/', '_').replace('\\', '_'), args.report_dir or DEFAULT_REPORT_DIRECTORY,
                                    args.result_format)


def _entries(path):
    return None if path is None else _guarded(PREPARATION, 'The exceptions cannot be read', azure_report.read_exceptions, path)


def _identity(args, options, dependencies):
    modes = {CredentialMode.CLI: args.cli, CredentialMode.SERVICE_PRINCIPAL: args.service_principal,
             CredentialMode.AUTH_INPUT: args.file_auth is not None, CredentialMode.MANAGED_IDENTITY: args.msi}
    mode, = (mode for mode, chosen in modes.items() if chosen)
    secret = args.client_secret
    if mode is CredentialMode.SERVICE_PRINCIPAL and secret is None and sys.stdin.isatty():
        secret = getpass.getpass('Client secret (not shown): ')  # Others on the computer could read an argument.
    credential = CredentialOptions(mode, args.tenant_id, args.client_id, secret, args.file_auth)
    source = AzureSource(credential, options, dependencies)
    return source, SubscriptionScope(source.credential.tenant_id, tuple(args.subscription_ids), args.all_subscriptions)


def _collect(args, profile, source, wanted, transport):
    time = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S%z')
    request = azure_report.request_of(wanted.tenant_id, _services(args), time, __version__, args.max_workers)
    return asyncio.run(azure_report.assess(source, wanted, request, transport, profile))


def _outcome(report, strict):
    """Declared limits of the collectors are always there. Other gaps are errors of this run, as in the earlier route."""
    if unapplied := sum(not one.item for one in report.details.exceptions):
        console.print_warning(f'{unapplied} exceptions were not applied; the report says why')
    if missing := sum(gap.reason in (NOT_ASSESSED, NOT_COLLECTED) for gap in report.results.inventory.gaps):
        console.print_warning(f'{missing} objects of the rule profile were not assessed or not found; the report names them')
    if not report.results.is_complete:
        console.print_warning('The assessment is incomplete; the report lists the missing evidence')
        if strict:
            return INCOMPLETE
    failed = any(gap.status is not GapStatus.UNSUPPORTED for gap in report.results.inventory.gaps)
    return ERRORS if failed else 0


if __name__ == '__main__':
    sys.exit(main())
