"""Required fields of results schema 1. Files are untrusted: a wrong type is an error that names the field."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


VERSION = 1
TOP_LEVEL = {'account_id': str, 'collection_status': dict, 'last_run': dict, 'metadata': dict, 'provider_code': str,
             'provider_name': str, 'report_schema_version': int, 'result_format': str, 'service_list': list, 'services': dict}
LAST_RUN = {'ruleset_about': str, 'ruleset_name': str, 'run_parameters': dict, 'summary': dict, 'time': str, 'version': str}
COLLECTION = {'version': int, 'status': str, 'complete': bool, 'checked_items': int, 'evidence_evaluated': bool,
              'compliance_verified': bool, 'issues': list}
ISSUE = {'status': str, 'scope': str, 'reason_code': str}
FINDING = {'description': str, 'path': str, 'level': str, 'service': str, 'items': list, 'checked_items': int,
           'flagged_items': int, 'dashboard_name': str}
OBSERVATION = {'resource_path': str, 'outcome': str}
SHOWN = 200  # Characters of a name from a file in a message.


class SchemaError(ValueError):
    """A file that is not what it should be. field: where, without the value, which may be sensitive."""

    def __init__(self, field: str, problem: str) -> None:
        self.field, self.problem = field, problem
        shown = field if len(field) <= SHOWN else field[:SHOWN] + '...'
        super().__init__(f'{ascii(shown)[1:-1]}: {problem}')


def typed(value: Any, kind: type, field: str) -> Any:
    """The value, if it has exactly this type. True is no number."""
    if type(value) is not kind:
        raise SchemaError(field, f'expected {kind.__name__}')
    return value


def optional(record: Mapping[str, Any], name: str, kind: type, where: str) -> Any:
    """A field that may be missing or null. Then it is None."""
    value = record.get(name)
    return None if value is None else typed(value, kind, f'{where}.{name}')


def required(value: Any, fields: Mapping[str, type], where: str) -> Any:
    """The object, if it has all these fields with their types."""
    typed(value, dict, where)
    for name, kind in fields.items():
        if name not in value:
            raise SchemaError(f'{where}.{name}', 'is missing')
        typed(value[name], kind, f'{where}.{name}')
    return value


def texts(record: Mapping[str, Any], name: str, where: str) -> list[str]:
    """A list of texts, empty if the field is missing."""
    values = optional(record, name, list, where) or []
    return [typed(value, str, f'{where}.{name}[{number}]') for number, value in enumerate(values)]


def number(record: Mapping[str, Any], name: str, where: str) -> int:
    value = typed(record.get(name, 0), int, f'{where}.{name}')
    if value < 0:
        raise SchemaError(f'{where}.{name}', 'is negative')
    return value


def one_of(value: str, choices: type, field: str) -> Any:
    """The member of an enumeration that a text names."""
    try:
        return choices(value)
    except ValueError:
        raise SchemaError(field, 'unknown value') from None
