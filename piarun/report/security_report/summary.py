"""Numbers of an integration file for the person at the terminal. No title, resource or observation is among them."""
from __future__ import annotations

from piarun.report.security_report.submission import Submission


def _counted(submission: Submission) -> str:
    levels = [finding['source_level'] for finding in submission.findings]
    return ', '.join(f'{levels.count(level)} {level}' for level in ('danger', 'warning', 'review'))


def summary(submission: Submission) -> list[str]:
    scan, findings = submission.scan, submission.findings
    excluded = ', '.join(f'{number} {name.removesuffix("_count").replace("_", " ")}'
                         for name, number in scan['excluded'].items() if name != 'unknown_item_count')
    complete = 'yes' if scan['complete'] else f'NO, {len(scan["gaps"])} gaps. A missing finding does not mean that all is well'
    return [f'Batch: {submission.batch_id}', f'SHA-256: {submission.digest}',
            f'Findings: {len(findings)} ({_counted(submission)})',
            f'Flagged resources: {sum(len(finding["resources"]) for finding in findings)}',
            f'Rules without a finding in the file: {excluded}',
            f'Unknown items: {scan["excluded"]["unknown_item_count"]}', f'Complete scan: {complete}']
