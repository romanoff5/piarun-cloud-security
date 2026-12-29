"""The catalogue of the AWS services: the only place that says which services there are and what each of them needs.

Every service has a file in `services/` with the name of the service. From these files come the menu of the report, the read
permissions of the published policy, the checks of the preflight, and the services that a gap concerns. `classes.py` adds the
collectors, because only Python can name them. What the fields mean is said at `Service`.
"""
from collections.abc import Mapping
import dataclasses
from functools import lru_cache
import json
from pathlib import Path
from types import MappingProxyType

FOLDER = Path(__file__).parent
NOTHING = MappingProxyType({})


@dataclasses.dataclass(frozen=True, slots=True)
class Service:
    """One service. Operations are named as `sdk-service:Operation`."""

    name: str
    group: str | None = None  # Of the menu. A service without a group is not in the menu.
    hidden: bool = False  # In the menu of the results, but not shown.
    resources: Mapping[str, str] = NOTHING  # {name: the way to them inside the service}. The collector counts NAME_count.
    hidden_resources: tuple[str, ...] = ()
    details_only: tuple[str, ...] = ()  # Resources whose page has no list at the left.
    summaries: tuple[str, ...] = ()
    also_known_as: tuple[str, ...] = ()  # Names of the SDK and of the rules for this service.
    part_of: str | None = None  # The service whose operations and gaps are also those of this one.
    operations: Mapping[str, Mapping[str, str]] = NOTHING  # {operation: {IAM action: access level}}
    also_needs: tuple[str, ...] = ()  # Operations that another service has.
    probes: Mapping[str, Mapping] = NOTHING  # How the preflight asks: `parameters`, a fixed `region`, or a reason to `skip` it.


@lru_cache(maxsize=1)
def services() -> Mapping[str, Service]:
    """Every service, by its name."""
    found = {file.stem: Service(file.stem, **_read(file)) for file in sorted((FOLDER / 'services').glob('*.json'))}
    return MappingProxyType(found)


@lru_cache(maxsize=1)
def common() -> Mapping:
    """What belongs to no service: operations of every scan, and notes for the check of the policy."""
    return MappingProxyType(_read(FOLDER / 'common.json'))


@lru_cache(maxsize=1)
def operations() -> Mapping[str, Mapping[str, str]]:
    """{operation: {IAM action: access level}} of everything that a scan can ask for."""
    found = dict(common()['operations'])
    for service in services().values():
        if twice := found.keys() & service.operations.keys():
            raise ValueError(f'{service.name} repeats operations of another service: {sorted(twice)}')
        found.update(service.operations)
    return MappingProxyType(found)


@lru_cache(maxsize=1)
def probes() -> Mapping[str, Mapping]:
    """{operation: how the preflight asks}, for those that need more than the operation itself."""
    return MappingProxyType({name: probe for service in services().values() for name, probe in service.probes.items()})


@lru_cache(maxsize=1)
def other_names() -> Mapping[str, str]:
    """{another name: the service}"""
    return MappingProxyType({name: service.name for service in services().values() for name in service.also_known_as})


def actions_for(service: str, operation: str) -> list[str]:
    """IAM actions of one operation. Empty if the catalogue does not have it."""
    return sorted(operations().get(f'{service}:{operation}', ()))


def services_of(name: str) -> set[str]:
    """The services that need an operation, or that a name of the SDK stands for. An unknown name stands for itself."""
    sdk_service = name.partition(':')[0]
    owner = other_names().get(sdk_service, sdk_service)
    return {owner} | {service.name for service in services().values()
                      if service.part_of == owner or name in service.also_needs}


def _read(file):
    return json.loads(file.read_text(encoding='utf-8'))
