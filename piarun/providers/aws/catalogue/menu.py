"""The menu of the report, made from the catalogue."""
from piarun.providers.aws.catalogue import services
from piarun.providers.aws.steps.surface import SUMMARIES

SURFACE = 'external attack surface'


def menu():
    """{group: {service: its entries}}. A group with an attack surface of its own has `summaries` beside its services."""
    found = {group: {'summaries': _summaries(f'service_groups.{group}.summaries', [SURFACE])} for group in SUMMARIES}
    for service in services().values():
        if service.group:
            found.setdefault(service.group, {})[service.name] = _entries(service)
    return found


def _entries(service):
    place = f'services.{service.name}'
    entries = {'resources': {name: _resource(service, place, name, way) for name, way in service.resources.items()}}
    if service.summaries:
        entries['summaries'] = _summaries(place, service.summaries)
    return {**entries, 'hidden': True} if service.hidden else entries


def _resource(service, place, name, way):
    entry = {'cols': 1 if name in service.details_only else 2, 'path': '.'.join(filter(None, (place, way, name)))}
    return {**entry, 'hidden': True} if name in service.hidden_resources else entry


def _summaries(place, names):
    return {name: {'cols': 1, 'path': f'{place}.{name.replace(" ", "_")}'} for name in names}
