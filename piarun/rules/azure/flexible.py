"""Transport and logging settings for Azure Flexible Server engines."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import partial

from piarun.model import CheckedItem, Inventory, Level, Resource, RuleText
from piarun.rules.azure._rule import AzureRule, boolean, children, field, observed, item


_TLS = ('TLSv1', 'TLSv1.1', 'TLSv1.2', 'TLSv1.3')


@dataclass(frozen=True, slots=True)
class Engine:
    name: str
    title: str
    reference: str
    tls_parameter: str

    @property
    def service(self) -> str:
        return f'{self.name}database'

    @property
    def kind(self) -> str:
        return f'{self.name}_flexible_server'


ENGINES = (
    Engine('postgresql', 'PostgreSQL', 'https://learn.microsoft.com/en-us/azure/postgresql/server-parameters/param-tls',
           'ssl_min_protocol_version'),
    Engine('mysql', 'MySQL', 'https://learn.microsoft.com/en-us/azure/mysql/flexible-server/security-tls-how-to-connect',
           'tls_version'),
)


@dataclass(frozen=True, slots=True)
class TransportPolicy:
    minimum_tls_version: str | None = None
    require_logging: bool = False

    def __post_init__(self) -> None:
        if self.minimum_tls_version is not None and self.minimum_tls_version not in _TLS:
            raise ValueError('Unrecognized Flexible Server minimum TLS version')


@dataclass(frozen=True, slots=True)
class _Parameter:
    engine: Engine
    name: str
    parse: Callable
    passes: Callable
    minimum: str | None = None


def _read(parameter: _Parameter, server: Resource, inventory: Inventory) -> Iterable[CheckedItem]:
    engine, name = parameter.engine, parameter.name
    path = f'{server.ref.id}/configurations/{name}'.casefold()
    entries = tuple(entry for entry in children(inventory, server, f'{engine.name}_flexible_parameter')
                    if entry.ref.id.casefold() == path)
    record = entries[0] if len(entries) == 1 else None
    configured, current, pending = _values(parameter, record)
    effective = current if current is not None else configured if pending is False else None
    if engine.name == 'mysql' and record and field(record, 'properties.currentValue') is not None:
        effective = current
    yield item(server, f'{engine.service}.parameter_{name}', observed(parameter.passes(effective)),
               {'parameterId': record.ref.id if record else None, 'configured': configured, 'current': current,
                'pendingRestart': pending, 'effective': effective, 'requiredMinimum': parameter.minimum})


def _values(parameter: _Parameter, resource: Resource | None) -> tuple:
    if resource is None:
        return None, None, None
    return (parameter.parse(field(resource, 'properties.value')),
            parameter.parse(field(resource, 'properties.currentValue')) if parameter.engine.name == 'mysql' else None,
            boolean(field(resource, 'properties.isConfigPendingRestart')))


def _switch(value: object) -> str | None:
    return value if isinstance(value, str) and value.lower() in {'on', 'off'} else None


def _switch_on(value: str | None) -> bool | None:
    return value.lower() == 'on' if value else None


def _tls_values(engine: Engine, value: object) -> tuple[str, ...] | None:
    if not isinstance(value, str):
        return None
    versions = tuple(part.strip() for part in value.split(',')) if engine.name == 'mysql' else (value,)
    return versions if all(version in _TLS for version in versions) else None


def _tls_passes(minimum: str, values: tuple[str, ...] | None) -> bool | None:
    return all(_TLS.index(value) >= _TLS.index(minimum) for value in values) if values else None


def transport_rules(engine: Engine, policy: TransportPolicy) -> tuple[AzureRule, ...]:
    settings = [
        ('secure-transport-not-required', 'Secure transport is not required', 'require_secure_transport',
         _switch, _switch_on, None),
    ]
    if policy.minimum_tls_version:
        settings.append(('tls-below-profile', 'Permitted TLS versions are below the profile', engine.tls_parameter,
                         partial(_tls_values, engine), partial(_tls_passes, policy.minimum_tls_version),
                         policy.minimum_tls_version))
    if policy.require_logging:
        log_parameter = 'audit_log_enabled' if engine.name == 'mysql' else 'log_connections'
        settings.append(('logging-setting-disabled', 'Required logging setting is disabled', log_parameter,
                         _switch, _switch_on, None))
    return tuple(
        AzureRule(f'azure.{engine.name}.{suffix}', engine.service, Level.WARNING, (engine.kind,),
                  RuleText(f'{engine.title} Flexible Server: {title}',
                           'The effective server setting falls short of the transport or logging requirement.',
                           f'Set {name} to the approved value and apply a restart if required.', (engine.reference,)),
                  partial(_read, _Parameter(engine, name, parse, passes, minimum)))
        for suffix, title, name, parse, passes, minimum in settings
    )
