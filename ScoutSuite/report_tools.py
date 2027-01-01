"""Tools for saved reports: export findings and compare two reports.

    python -m ScoutSuite.report_tools export RESULTS --format csv --output findings.csv
    python -m ScoutSuite.report_tools compare BEFORE AFTER --output comparison.json
    python -m ScoutSuite.report_tools history RESULTS --output previous.json
    python -m ScoutSuite.report_tools export-security-report RESULTS --output findings.json

No provider and no cloud credentials are used. Only send-security-report uses the network, for the address that it is given.
The output contains real identifiers, so treat it as confidentially as the report.
"""
import argparse
import json
import os
import sys

from ScoutSuite.bridge import security_report
from ScoutSuite.bridge.finding_exports import (
    CHANGES, FORMATS, NOT_ASSESSABLE, UNCHANGED, compare_results, finding_rows, history_json, load_results)


def _parser():
    parser = argparse.ArgumentParser(prog='scout-report', description='Export or compare saved Piarun Cloud Security reports, offline.')
    commands = parser.add_subparsers(dest='command', required=True)
    export = commands.add_parser('export', help='Write one row per finding')
    export.add_argument('results', help='scoutsuite_results_*.js or .db file of a report')
    export.add_argument('--format', choices=sorted(FORMATS), default='jsonl')
    export.add_argument('--output', help='File to write; default: standard output')
    export.add_argument('--flagged-only', action='store_true',
                        help='Leave out excepted, unknown and not fully assessed rows')
    export.add_argument('--force', action='store_true', help='Overwrite the output file')
    compare = commands.add_parser('compare', help='Show what changed between two reports of one account')
    compare.add_argument('before', help='Results file of the earlier report')
    compare.add_argument('after', help='Results file of the later report')
    compare.add_argument('--output', help='Also write the full comparison to this JSON file')
    compare.add_argument('--fail-on-new', action='store_true', help='Exit with 1 if a finding is new or first assessed')
    compare.add_argument('--force', action='store_true', help='Overwrite the output file')
    history = commands.add_parser('history', help='Write a saved report for import into the offline scan history')
    history.add_argument('results', help='scoutsuite_results_*.js or .db file of a report')
    history.add_argument('--output', help='File to write; default: standard output')
    history.add_argument('--force', action='store_true', help='Overwrite the output file')
    security_report.add_commands(commands)
    return parser


def _write(path, text, force):
    if path is None:
        sys.stdout.write(text)
        return
    # Readable by the owner only, where the platform supports it.
    flags = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if force else os.O_EXCL)
    with os.fdopen(os.open(path, flags, 0o600), 'w', encoding='utf-8', newline='') as output:
        output.write(text)


def _printable(value):
    """Names come from the scanned account: never let them drive the terminal."""
    return ''.join(character if character.isprintable() else '?' for character in value)


def _summary(comparison):
    lines = [f"Account {comparison['account_id']} ({comparison['provider']}): {comparison['before']} -> {comparison['after']}"]
    lines += ['Warning: ' + text for text in comparison['warnings']]
    lines += [f'  {change}: {comparison["counts"][change]}' for change in CHANGES]
    for change in CHANGES:
        rows = [row for row in comparison['items'] if row['change'] == change]
        if not rows or change == UNCHANGED:
            continue
        lines.append(f'\n{change}:')
        for row in rows:
            detail = row['reason'] or ', '.join(f'{key} {old} -> {new}' for key, (old, new) in row['changes'].items())
            subject = row['resource_arn'] or row['resource_name'] or row['resource_path']
            lines.append(f"  [{row['level']}] {row['rule_id']}: {subject}" + (f' ({detail})' if detail else ''))
    if comparison['counts'][NOT_ASSESSABLE]:
        lines.append(f'\n"{NOT_ASSESSABLE}" is not a fix: the later report did not collect enough to tell.')
    return ''.join(_printable(line) + '\n' for text in lines for line in text.split('\n'))


def main(arguments=None):
    args = _parser().parse_args(arguments)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    try:
        if args.command in (security_report.EXPORT, security_report.SEND):
            return security_report.run(args)
        if args.command == 'history':
            _write(args.output, history_json(args.results), args.force)
            return 0
        if args.command == 'export':
            results = load_results(args.results)
            rows = finding_rows(results)
            if args.flagged_only:
                rows = [row for row in rows if row['status'] == 'flagged']
            _write(args.output, FORMATS[args.format](rows, results), args.force)
            return 0
        comparison = compare_results(load_results(args.before), load_results(args.after))
        if args.output:
            _write(args.output, json.dumps(comparison, indent=1, ensure_ascii=False) + '\n', args.force)
        sys.stdout.write(_summary(comparison))
        found = comparison['counts']['new'] + comparison['counts']['first_assessed']
        return 1 if args.fail_on_new and found else 0
    except FileExistsError:
        print(f'{args.output} exists; use --force to overwrite it', file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f'Cannot process the report: {error}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
