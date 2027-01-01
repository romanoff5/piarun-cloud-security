"""A rule profile for Azure: a JSON file with the requirements of an organization, which turn on the rules that need them.

Its settings have the structure of piarun.rules.azure.AzureProfile. What is left out keeps the value of the baseline. A name or
value that is not known is an error, because a requirement that nobody checks would look like one that is met.
"""

from collections.abc import Callable, Iterable, Mapping
import dataclasses
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from typing import Any

from piarun.contracts import SchemaError
from piarun.contracts.checks import typed
from piarun.contracts.files import read_content
from piarun.contracts.json_text import Limits, parse
from piarun.rules import Rule
from piarun.rules.azure import AzureProfile, rules as azure_rules
from piarun.rules.azure.defender import AssessmentPolicy
from piarun.rules.azure.monitor import AlertRequirement
from piarun.scan.azure.catalogue import AZURE_CATALOG
from piarun.scan.azure.profile_objects import NamedObject, check_identifiers, every_form, is_identifier, named_objects


FORMAT, FORMAT_VERSION = 'piarun-azure-rule-profile', 1
FIELDS = {'format': str, 'format_version': int, 'name': str, 'version': str, 'settings': dict, 'optional_reads': list}
LIMITS = Limits(size=2 ** 20, depth=10)
LONGEST_AGE = 3650  # Days.
_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,99}')
# A rule that could never decide without an optional read. Each one needs a permission, so the file has to ask for it.
_NEEDED = {'conditional_access_policy_ids': {'aad.conditional_access'},
           'directory_role_template_ids': {'aad.role_assignments', 'aad.role_definitions'}}


@dataclasses.dataclass(frozen=True, slots=True)
class RuleProfile:
    """A checked file. document: all of it, which a report keeps, so that a replay has the same requirements."""

    document: Mapping[str, Any]

    @property
    def optional_reads(self) -> frozenset[str]:
        return frozenset(self.document['optional_reads'])

    @property
    def objects(self) -> tuple[NamedObject, ...]:
        """Azure objects that a requirement names. One that was not collected is a gap."""
        return tuple(named_objects(self.document['settings']))

    def rules(self, time: str, subscriptions: Iterable[str] = ()) -> tuple[Rule, ...]:
        """time: of the collection. The age of an assessment by Defender counts from it, also in a later replay.

        subscriptions: the assessed ones, where the built-in roles of the profile are looked for.
        """
        try:
            moment = datetime.fromisoformat(time)
        except ValueError:
            raise SchemaError('last_run.time', 'is not a time') from None
        if moment.utcoffset() is None:
            raise SchemaError('last_run.time', 'has no time zone')
        return azure_rules(_Settings(moment, tuple(subscriptions)).read(AzureProfile(), self.document['settings'], 'settings'))


def load_profile(path: Path) -> RuleProfile:
    """Raises SchemaError and OSError."""
    try:
        text = read_content(path, LIMITS).decode('utf-8-sig')
    except UnicodeDecodeError:
        raise SchemaError(path.name, 'not UTF-8') from None
    return check_profile(parse(text, LIMITS, path.name))


def check_profile(data: Any) -> RuleProfile:
    """The object of a file. It is not trusted. Raises SchemaError, which names the field and never its value."""
    typed(data, dict, 'profile')
    _only(data, FIELDS, 'profile')
    for name, kind in FIELDS.items():
        if name not in data and name != 'optional_reads':
            raise SchemaError(f'profile.{name}', 'is missing')
        typed(data.get(name, []), kind, f'profile.{name}')
    if (data['format'], data['format_version']) != (FORMAT, FORMAT_VERSION):
        raise SchemaError('profile.format', f'expected {FORMAT} with format_version {FORMAT_VERSION}')
    for name in ('name', 'version'):
        if not _NAME.fullmatch(data[name]):
            raise SchemaError(f'profile.{name}', 'expected up to 100 letters, digits, spaces and . _ -')
    profile = RuleProfile({**data, 'optional_reads': _reads(data.get('optional_reads', []))})
    profile.rules(datetime.now(timezone.utc).isoformat())
    _check_reads(profile)
    return profile


def _only(data: Mapping[str, Any], known: Any, where: str) -> None:
    if unknown := sorted(set(data) - set(known)):
        raise SchemaError(f'{where}.{unknown[0]}', 'unknown name')


def _reads(values: list[Any]) -> list[str]:
    for number, value in enumerate(values):
        where = f'profile.optional_reads[{number}]'
        if typed(value, str, where) not in AZURE_CATALOG.optional:
            raise SchemaError(where, f'expected one of {", ".join(sorted(AZURE_CATALOG.optional))}')
    if len(set(values)) != len(values):
        raise SchemaError('profile.optional_reads', 'a read occurs twice')
    return sorted(values)


def _check_reads(profile: RuleProfile) -> None:
    for name, needed in _NEEDED.items():
        if name in profile.document['settings'].get('identity', {}) and (missing := needed - profile.optional_reads):
            raise SchemaError(f'settings.identity.{name}', f'needs {", ".join(sorted(missing))} in optional_reads')


@dataclasses.dataclass(frozen=True, slots=True)
class _Settings:
    """Reads the settings. time, subscriptions: see RuleProfile.rules()."""

    time: datetime
    subscriptions: tuple[str, ...]

    def read(self, baseline: Any, data: Any, where: str) -> Any:
        """baseline: an object of piarun.rules.azure, whose fields are the names that may occur."""
        typed(data, dict, where)
        _only(data, (field.name for field in dataclasses.fields(baseline)), where)
        given = {name: self._value(name, getattr(baseline, name), value, f'{where}.{name}') for name, value in data.items()}
        return _made(dataclasses.replace, where, baseline, **given)

    def _value(self, name: str, baseline: Any, value: Any, where: str) -> Any:
        if dataclasses.is_dataclass(baseline):
            return self.read(baseline, value, where)
        if is_identifier(name):
            found = check_identifiers(name, value, where)
            return every_form(found, self.subscriptions) if name == 'privileged_arm_role_ids' else found
        if name.endswith('_ports'):
            return _ports(value, where)
        if name == 'assessments':
            return self._assessments(value, where)
        if name == 'activity_alerts':
            return _alerts(value, where)
        kind = bool if type(baseline) is bool else str if name == 'minimum_tls_version' else int
        return typed(value, kind, where)

    def _assessments(self, value: Any, where: str) -> AssessmentPolicy:
        _exactly(value, ('ids', 'max_age_days'), where)
        days = typed(value['max_age_days'], int, f'{where}.max_age_days')
        if not 1 <= days <= LONGEST_AGE:
            raise SchemaError(f'{where}.max_age_days', f'expected 1 to {LONGEST_AGE}')
        return AssessmentPolicy(check_identifiers('assessments', value['ids'], f'{where}.ids'), self.time, timedelta(days))


def _exactly(value: Any, names: tuple[str, ...], where: str) -> None:
    _only(typed(value, dict, where), names, where)
    if missing := [name for name in names if name not in value]:
        raise SchemaError(f'{where}.{missing[0]}', 'is missing')


def _made(make: Callable[..., Any], where: str, *values: Any, **fields: Any) -> Any:
    """The policy classes refuse what their rules cannot use. Their messages have no value of the file."""
    try:
        return make(*values, **fields)
    except ValueError as error:
        raise SchemaError(where, str(error)) from None


def _ports(value: Any, where: str) -> frozenset[int]:
    ports = [typed(one, int, f'{where}[{number}]') for number, one in enumerate(typed(value, list, where))]
    if not ports or len(set(ports)) != len(ports) or not all(1 <= port <= 65535 for port in ports):
        raise SchemaError(where, 'expected different ports from 1 to 65535')
    return frozenset(ports)


def _alerts(value: Any, where: str) -> tuple[AlertRequirement, ...]:
    if not typed(value, list, where):
        raise SchemaError(where, 'is empty')
    names, found = ('scope', 'category', 'operation'), []
    for number, one in enumerate(value):
        place = f'{where}[{number}]'
        _exactly(one, names, place)
        fields = {name: typed(one[name], str, f'{place}.{name}') for name in names}
        check_identifiers('alert_scope', [fields['scope']], f'{place}.scope')
        found.append(_made(AlertRequirement, place, **fields))
    return tuple(found)
