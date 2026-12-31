"""What an Azure report says beyond results schema 1, and its files. An additive field; other readers ignore it."""
from piarun.contracts.azure.details import (
    AppliedException, AzureDetails, DisputedObservation, ReadRecord, Reference, ScopeRecord)
from piarun.contracts.azure.tenant_file import (
    TenantReport, check_seal, from_payload, read_tenant_report, sealed, to_payload, write_tenant_report)
from piarun.contracts.azure.tenant_tree import read_scopes

__all__ = ['AppliedException', 'AzureDetails', 'DisputedObservation', 'ReadRecord', 'Reference', 'ScopeRecord', 'TenantReport',
           'check_seal', 'from_payload', 'read_scopes', 'read_tenant_report', 'sealed', 'to_payload', 'write_tenant_report']
