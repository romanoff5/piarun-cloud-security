"""Independent Azure Public rules for use with the Piarun AssessmentEngine."""

from __future__ import annotations

from dataclasses import dataclass

from piarun.rules import Rule
from piarun.rules.azure import (
    appservice, compute, defender, flexible, flexible_posture, identity, monitor, network,
    sql, sql_protection, storage, storage_recovery, vault,
)


@dataclass(frozen=True, slots=True)
class InfrastructureProfile:
    network: network.NetworkPolicy = network.NetworkPolicy()
    compute: compute.ComputePolicy = compute.ComputePolicy()
    blob_storage: storage.StoragePolicy = storage.StoragePolicy()
    blob_recovery: storage_recovery.RecoveryPolicy = storage_recovery.RecoveryPolicy()


@dataclass(frozen=True, slots=True)
class FlexibleProfile:
    transport: flexible.TransportPolicy = flexible.TransportPolicy()
    posture: flexible_posture.PosturePolicy = flexible_posture.PosturePolicy()


@dataclass(frozen=True, slots=True)
class DatabaseProfile:
    sql: sql.SqlPolicy = sql.SqlPolicy()
    postgresql: FlexibleProfile = FlexibleProfile()
    mysql: FlexibleProfile = FlexibleProfile()


@dataclass(frozen=True, slots=True)
class PlatformProfile:
    defender: defender.DefenderPolicy = defender.DefenderPolicy()
    monitor: monitor.MonitorPolicy = monitor.MonitorPolicy()
    web: appservice.WorkloadPolicy = appservice.WorkloadPolicy()


@dataclass(frozen=True, slots=True)
class AzureProfile:
    identity: identity.IdentityPolicy = identity.IdentityPolicy()
    infrastructure: InfrastructureProfile = InfrastructureProfile()
    databases: DatabaseProfile = DatabaseProfile()
    platform: PlatformProfile = PlatformProfile()


def rules(profile: AzureProfile = AzureProfile()) -> tuple[Rule, ...]:
    """Return rules for the retained Azure Public resource contracts."""
    assets = profile.infrastructure
    platform = profile.platform
    databases = profile.databases
    return (
        *identity.rules(profile.identity), *network.rules(assets.network),
        *compute.rules(assets.compute), *storage.rules(assets.blob_storage),
        *storage_recovery.rules(assets.blob_recovery), *vault.RULES,
        *sql.rules(databases.sql), *sql_protection.rules(),
        *_flexible_rules(databases), *defender.rules(platform.defender),
        *monitor.rules(platform.monitor), *appservice.rules(platform.web),
    )


def _flexible_rules(profile: DatabaseProfile) -> tuple[Rule, ...]:
    engines = zip(flexible.ENGINES, (profile.postgresql, profile.mysql), strict=True)
    return tuple(
        rule for engine, selected in engines
        for rule in (*flexible.transport_rules(engine, selected.transport),
                     *flexible_posture.rules(engine, selected.posture))
    )
