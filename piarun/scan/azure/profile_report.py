"""A report of an assessment whose rules come from a rule profile."""

from collections.abc import Iterable
from dataclasses import replace

from piarun.contracts.azure import TenantReport
from piarun.model import Finding, Results, freeze
from piarun.scan.azure.profile_objects import missing_objects
from piarun.scan.azure.rule_profile import RuleProfile


def with_profile(report: TenantReport, scopes: Iterable[Results], profile: RuleProfile | None) -> TenantReport:
    """The report keeps the whole file, and says which of the named objects it cannot say anything about.

    scopes: what the report was made from. A replay calls this again, so the gaps are always those of the present profile.
    """
    document = freeze({} if profile is None else profile.document)
    missing = tuple(missing_objects(report.results.account, scopes, profile.objects)) if profile else ()

    def limited(finding: Finding) -> Finding:
        gaps = [gap for one, gap in missing if finding.rule_id in one.rules]
        return replace(finding, gaps=(*finding.gaps, *gaps)) if gaps else finding

    inventory = replace(report.results.inventory, gaps=(*report.results.inventory.gaps, *(gap for _, gap in missing)))
    results = replace(report.results, inventory=inventory, findings=tuple(map(limited, report.results.findings)))
    return replace(report, results=results, details=replace(report.details, rule_profile=document))
