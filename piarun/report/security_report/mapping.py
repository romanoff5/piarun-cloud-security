"""Saved results to a document of contract v1. Nothing is invented: what the results do not have is null or an error."""
from __future__ import annotations

import dataclasses
import datetime
from typing import Any

from piarun.contracts.saved_file import Judged, SavedFile
from piarun.model import Finding, Inventory, Level, Outcome
from piarun.report.security_report.gaps import gaps_of
from piarun.report.security_report.identity import external_id
from piarun.report.security_report.problems import ContractError
from piarun.report.security_report.resources import Attributed, attribute
from piarun.report.security_report.sensitive import is_plain_address, redact


EXCLUDED = ('omitted_unattributable', 'excepted', 'review_only', 'unknown_only', 'secure', 'not_applicable')


@dataclasses.dataclass(frozen=True, slots=True)
class Mapped:
    """left_out: references that contract v1 does not allow, because they have no HTTPS or something secret."""

    document: dict[str, Any]
    left_out: int


def completion_time(text: str) -> str | None:
    """The time of the report in UTC. A time without a zone could be meant anywhere, so it is an error."""
    if not text:
        return None
    try:
        time = datetime.datetime.fromisoformat(text)
        if time.tzinfo is None:
            raise ContractError('last_run.time', 'has no time zone')
        return time.astimezone(datetime.timezone.utc).replace(tzinfo=None).isoformat() + 'Z'
    except (ValueError, OverflowError) as error:
        raise error if isinstance(error, ContractError) else ContractError('last_run.time', 'is no time') from None


def category(finding: Finding) -> str:
    """Why a finding is not in the file. The first reason that applies counts."""
    reasons = (bool(finding.flagged), bool(finding.excepted), finding.level is Level.REVIEW, finding.lacks_data,
               finding.numbers.secure > 0, True)
    return next(name for name, applies in zip(EXCLUDED, reasons) if applies)


def _status(finding: Finding, judged: Judged, attributed: Attributed) -> str:
    if finding.lacks_data or attributed.nameless:
        return 'incomplete'
    return 'review' if judged.for_review else 'flagged'


def _references(finding: Finding) -> list[str]:
    return [address for address in dict.fromkeys(finding.text.references) if is_plain_address(address)]


def _finding(saved: SavedFile, finding: Finding, attributed: Attributed) -> dict[str, Any]:
    account, judged = saved.results.account, saved.about(finding)
    return {
        'external_id': external_id(account.provider, account.account, finding.rule_id), 'rule_id': finding.rule_id,
        'source_level': finding.level.value, 'source_status': _status(finding, judged, attributed),
        'title': redact(finding.text.title), 'description': redact(finding.text.rationale) or None, 'impact': None,
        'remediation': redact(finding.text.remediation) or None,
        'classification': redact('\n'.join(judged.mappings)) or None,
        'references': _references(finding), 'resources': list(attributed.rows)}


def _attributed(findings: tuple[Finding, ...], inventory: Inventory) -> dict[str, Attributed]:
    """By rule ID, because that is how the receiver names a finding."""
    found: dict[str, Attributed] = {}
    for finding in findings:
        if finding.rule_id in found:
            raise ContractError(finding.rule_id, 'is a rule of two services')
        found[finding.rule_id] = attribute(finding, inventory)
    return found


def to_document(saved: SavedFile, batch_id: str) -> Mapped:
    """Raises ContractError if the results lack something that the contract needs. The caller checks the document."""
    results = saved.results
    attributed = _attributed(results.findings, results.inventory)
    included = [finding for finding in results.findings if attributed[finding.rule_id].rows]
    excluded = [category(finding) for finding in results.findings if not attributed[finding.rule_id].rows]
    gaps = gaps_of(results, {rule: found.nameless for rule, found in attributed.items()})
    unknown = sum(len(finding.with_outcome(Outcome.UNKNOWN)) for finding in results.findings)
    scan = {
        'scan_id': saved.digest, 'provider': results.account.provider, 'account_id': results.account.account,
        'scanner_version': results.run.version, 'completed_at': completion_time(results.run.time), 'complete': not gaps,
        'gaps': gaps,
        'excluded': {**{f'{name}_count': excluded.count(name) for name in EXCLUDED}, 'unknown_item_count': unknown}}
    findings = sorted((_finding(saved, finding, attributed[finding.rule_id]) for finding in included),
                      key=lambda finding: finding['rule_id'])
    left_out = sum(len(dict.fromkeys(finding.text.references)) - len(_references(finding)) for finding in included)
    return Mapped({'contract_version': 1, 'batch_id': batch_id, 'scan': scan, 'findings': findings}, left_out)
