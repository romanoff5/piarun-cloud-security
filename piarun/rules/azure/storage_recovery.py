"""Profile-defined Blob service recovery controls."""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Outcome, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, boolean, field, item, observed


_SERVICE = 'storageaccounts.blob_services'
_REFERENCE = 'https://learn.microsoft.com/en-us/rest/api/storagerp/blob-services/get-service-properties'


@dataclass(frozen=True, slots=True)
class RecoveryPolicy:
    blob_soft_delete_days: int | None = None
    container_soft_delete_days: int | None = None
    require_blob_versioning: bool = False
    point_in_time_restore_days: int | None = None

    def __post_init__(self) -> None:
        days = (self.blob_soft_delete_days, self.container_soft_delete_days, self.point_in_time_restore_days)
        if any(value is not None and (type(value) is not int or value < 1) for value in days):
            raise ValueError('Blob recovery minimum must be a positive number of days')


def _recovery(property_name: str, minimum: int | None, resource: Resource, _: Inventory) -> Iterable[CheckedItem]:
    prefix = 'properties.' + property_name
    if minimum is None:
        enabled = boolean(field(resource, prefix))
        yield item(resource, _SERVICE, observed(enabled), {'enabled': enabled})
        return
    enabled = boolean(field(resource, prefix + '.enabled'))
    value = field(resource, prefix + '.days')
    days = value if type(value) is int and value > 0 else None
    outcome = Outcome.INSECURE if enabled is False else observed(days >= minimum if enabled and days else None)
    yield item(resource, _SERVICE, outcome, {'enabled': enabled, 'retentionDays': days, 'requiredMinimumDays': minimum})


def rules(policy: RecoveryPolicy) -> tuple[AzureRule, ...]:
    controls = (
        ('blob-soft-delete', 'Blob soft delete', 'deleteRetentionPolicy', policy.blob_soft_delete_days),
        ('container-soft-delete', 'Container soft delete', 'containerDeleteRetentionPolicy',
         policy.container_soft_delete_days),
        ('blob-versioning', 'Blob versioning', 'isVersioningEnabled', None),
        ('blob-restore', 'Blob point-in-time restore', 'restorePolicy', policy.point_in_time_restore_days),
    )
    return tuple(AzureRule(
        f'azure.storage.{suffix}-required', 'storageaccounts', Level.WARNING, ('blob_service',),
        RuleText(f'{title} is below the recovery profile', 'Missing recovery settings can make deletion irreversible.',
                 f'Configure {title.lower()} for eligible Blob services according to the profile.', (_REFERENCE,)),
        partial(_recovery, path, days)) for suffix, title, path, days in controls
        if days is not None or (suffix == 'blob-versioning' and policy.require_blob_versioning))
