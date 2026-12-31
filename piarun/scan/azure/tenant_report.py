"""The report of an assessment: results of the tenant, and what schema 1 has no place for."""

from dataclasses import replace

from piarun.contracts.azure import (
    AzureDetails, DisputedObservation, ReadRecord, Reference, ScopeRecord, TenantReport, read_scopes, to_payload)
from piarun.engine import path_of
from piarun.model import CheckedItem, Outcome, Place, ResourceRef, Results, Run, freeze
from piarun.providers.azure.collectors.catalog import CollectorCatalog
from piarun.providers.azure.evidence import Subscription
from piarun.scan.azure.assessment import AzureAssessment
from piarun.scan.azure.catalogue import AZURE_CATALOG, ENTRA
from piarun.scan.azure.tenant_view import TenantView


def tenant_report(assessment: AzureAssessment, tenant: Place, run: Run,
                  catalog: CollectorCatalog = AZURE_CATALOG) -> TenantReport:
    """tenant: the whole account that the report is about."""
    view = TenantView(tenant)
    results = view.results(assessment.scopes, assessment.selection.gaps, run)
    report = TenantReport(results, _details(assessment, view))
    kinds = kinds_of(catalog)
    restored = {resource.ref: resource for resource in read_scopes(to_payload(report), kinds)}
    collected = {resource.ref: resource for scope in assessment.scopes for resource in scope.inventory.resources}
    return replace(report, details=replace(report.details, replayable=restored == collected))


def kinds_of(catalog: CollectorCatalog) -> dict[str, frozenset[str]]:
    found: dict[str, set[str]] = {}
    for operation in catalog.operations:
        found.setdefault(operation.service, set()).add(operation.kind)
    return {service: frozenset(kinds) for service, kinds in found.items()}


def _path(ref: ResourceRef) -> str:
    return path_of(CheckedItem(ref, Outcome.UNKNOWN))


def _details(assessment: AzureAssessment, view: TenantView) -> AzureDetails:
    known = {one.subscription_id.casefold(): one for one in assessment.selection.observations}
    verified = {one.subscription_id.casefold() for one in assessment.selection.accounts}
    scopes = tuple(_scope(results, known.get(results.account.account.casefold()), verified) for results in assessment.scopes)
    references = tuple(Reference(_path(view.ref(one.source)), one.name, one.target_id, one.status.value,
                                 _path(view.ref(one.target)) if one.target else '') for one in assessment.relations)
    reads = tuple(ReadRecord(one.key, one.version, one.permission, one.enabled) for one in assessment.operations)
    disputed = tuple(DisputedObservation(_path(view.ref(one.ref)), one.properties) for one in assessment.disputed)
    return AzureDetails(view.tenant.account, scopes, assessment.selection.gaps, references, reads, disputed)


def _scope(results: Results, observed: Subscription | None, verified: set[str]) -> ScopeRecord:
    account, entra = results.account.account, ENTRA in results.services
    values = {} if observed is None else {
        'display_name': observed.display_name, 'state': observed.state, 'authorization_source': observed.authorization_source,
        'managed_by_tenants': observed.managed_by_tenants, 'policies': observed.policies, 'tags': observed.tags}
    return ScopeRecord('tenant' if entra else 'subscription', account, entra or account.casefold() in verified,
                       results.limited, results.services, results.inventory.gaps,
                       freeze({name: value for name, value in values.items() if value is not None}))
