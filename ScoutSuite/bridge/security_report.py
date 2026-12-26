"""The two commands of scout-report for Piarun Security Report: write a file offline, and send a file that was written."""
import getpass
from pathlib import Path
import sys

from piarun.report.security_report import ContractError, NotSent, Refused, Unconfirmed, export, from_file, summary


EXPORT, SEND = 'export-security-report', 'send-security-report'
FAILED, REFUSED, UNCONFIRMED = 2, 3, 4  # Exit codes. 2 is that of the other commands: nothing was written or sent.


def add_commands(commands):
    offline = commands.add_parser(EXPORT, help='Write findings for Piarun Security Report to a file, offline',
                                  allow_abbrev=False)
    offline.add_argument('results', help='scoutsuite_results_*.js or .db file of a report')
    offline.add_argument('--output', required=True, help='File to write. Only its owner can read it')
    offline.add_argument('--force', action='store_true', help='Overwrite the output file. It gets a new batch ID')
    online = commands.add_parser(SEND, help='Send such a file to an assessment, over HTTPS with a client certificate',
                                 allow_abbrev=False)
    online.add_argument('file', help=f'File that {EXPORT} has written')
    online.add_argument('--origin', required=True, help='https://HOST or https://HOST:PORT of the integration service')
    online.add_argument('--assessment-id', required=True, help='Assessment that gets the findings as drafts')
    online.add_argument('--client-cert', required=True, help='Client certificate with its chain, PEM')
    online.add_argument('--client-key', required=True, help='Private key of the certificate, PEM. A password is asked for')
    online.add_argument('--ca-file', help='Certificate authority of the server, PEM. Default: those that the system trusts')
    online.add_argument('--send-without-asking', action='store_true', help='For automation: do not ask for confirmation')


def _printable(text):
    """Names come from the scanned account: never let them drive the terminal."""
    return ''.join(character if character.isprintable() else '?' for character in text)


def _say(*lines):
    print(*map(_printable, lines), sep='\n', flush=True)


def _export(args):
    exported = export(Path(args.results), Path(args.output), args.force)
    left_out = f'References left out, because they are no plain HTTPS address: {exported.left_out}'
    _say(f'Written: {args.output}', *summary(exported.submission), *([left_out] if exported.left_out else []),
         'The file is as confidential as the report. It was not sent.')
    return 0


def _credentials(args):
    from piarun.report.security_report.tls import Credentials

    def ask():
        if args.send_without_asking or not sys.stdin.isatty():
            raise ContractError('client key', 'needs a password, and nobody can be asked for it')
        return getpass.getpass('Password of the client key: ')

    return Credentials(Path(args.client_cert), Path(args.client_key), Path(args.ca_file) if args.ca_file else None, ask)


def _is_confirmed(args):
    if args.send_without_asking:
        return True
    try:
        if sys.stdin.isatty():  # The null device of Windows says so as well, and then ends at once.
            return input('Type the assessment ID to send: ').strip() == args.assessment_id
    except EOFError:
        pass
    raise ContractError('confirmation', 'is not possible without a terminal. Automation needs --send-without-asking')


def _send(args):
    # Imported here, so that no other command loads the code that opens a connection.
    from piarun.report.security_report.destination import destination
    from piarun.report.security_report.sending import send
    from piarun.report.security_report.tls import client_context
    submission = from_file(Path(args.file))
    target = destination(args.origin, args.assessment_id)
    context = client_context(_credentials(args))
    account = f'Account: {submission.scan["account_id"]} ({submission.scan["provider"]})'
    _say(f'Destination: {target.origin}', f'Assessment: {target.assessment}', account, *summary(submission))
    if not _is_confirmed(args):
        _say('Not sent.')
        return FAILED
    receipt = send(submission, target, context)
    before = 'Imported before' if receipt.replayed else 'Imported'
    _say(f'{before}: {receipt.created} new drafts, {receipt.existing} findings that the assessment had already')
    return 0


def run(args):
    """The exit code. ValueError and OSError are left to the caller, as for the other commands."""
    try:
        return _export(args) if args.command == EXPORT else _send(args)
    except NotSent as error:
        print(f'Not sent. {error}.', file=sys.stderr)
        return FAILED
    except Refused as error:
        print(f'Refused, nothing was imported. {error}.', file=sys.stderr)
        return REFUSED
    except Unconfirmed as error:
        print(f'It is unknown whether the file was imported. {error}. Keep the file. Sending the same file to the same '
              'assessment again is safe.', file=sys.stderr)
        return UNCONFIRMED
