"""Read the collected services for the steps that reconcile coverage between them."""
from datetime import datetime, timezone


def _regions(services, name, selected):
    if name not in selected:
        return None
    obj = services.get(name)
    if not isinstance(obj, dict) or not isinstance(obj.get('regions'), dict):
        return None
    return obj['regions']


def _source(services, name, selected):
    return services.get(name) if name in selected and isinstance(
        services.get(name), dict) else None


def _values(dictionary):
    return dictionary.values() if isinstance(dictionary, dict) else ()


def _timestamp(value):
    if isinstance(value, datetime):
        date = value
    elif isinstance(value, str):
        try:
            date = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            return None
    else:
        return None
    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)
    return date.astimezone(timezone.utc)
