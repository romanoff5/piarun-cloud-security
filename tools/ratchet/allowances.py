"""Compare violations with what is allowed. An allowance is {(path, symbol, metric): value}. Nothing here reads files."""
import datetime
import json

from tools.ratchet.metrics import LANGUAGES, LIMITS


FIELDS = {'path': str, 'symbol': str, 'metric': str, 'value': int, 'reason': str, 'alternatives': str, 'approval': str,
          'ticket': str, 'expires': str}


def to_json(allowed):
    tree = {}
    for (path, symbol, metric), value in allowed.items():
        tree.setdefault(path, {}).setdefault(symbol, {})[metric] = value
    return json.dumps({'limits': LIMITS, 'measured': sorted(LANGUAGES), 'violations': tree}, indent=1, sort_keys=True) + '\n'


def from_json(text):
    data = json.loads(text)
    if data['limits'] != LIMITS:
        raise ValueError(f'The baseline was made for other limits: {data["limits"]}')
    return {(path, symbol, metric): value for path, symbols in data['violations'].items()
            for symbol, metrics in symbols.items() for metric, value in metrics.items()}


def not_covered(text):
    """Languages that have metrics now, and had none when this baseline was written. The first ones knew Python only."""
    return sorted(set(LANGUAGES) - set(json.loads(text).get('measured', ['python'])))


def describe(key):
    path, symbol, metric = key
    return f'{path} {symbol or "(file)"} {metric}'


def compare(allowed, found, excepted=()):
    """Problems of the code. A lower value is one too, because the baseline must follow it."""
    excepted, problems = dict(excepted), []
    for key in sorted(set(allowed) | set(found)):
        limit, value = allowed.get(key, 0), found.get(key, 0)
        if value > max(limit, excepted.get(key, 0)):
            problems.append(f'{describe(key)}: {value}, allowed {limit or LIMITS[key[2]]}')
        elif value < limit:
            now = value or 'within the limit'
            problems.append(f'{describe(key)}: better than the baseline ({now}, was {limit}). Run "update"')
    return problems + [f'{describe(key)}: the exception is not needed any more' for key in sorted(excepted)
                       if found.get(key, 0) <= allowed.get(key, 0)]


def loosened(before, after):
    """Problems of a baseline: values that are higher than, or missing in, the one of the earlier commit."""
    return [f'{describe(key)}: the baseline was raised from {before.get(key, 0) or LIMITS[key[2]]} to {value}'
            for key, value in sorted(after.items()) if value > before.get(key, 0)]


def rename(allowed, renamed):
    """Follow files that Git calls renamed. renamed: {old path: new path}."""
    return {(renamed.get(path, path), symbol, metric): value for (path, symbol, metric), value in allowed.items()}


def relocate(allowed, needed, old_contents, new_contents):
    """Follow code that moved unchanged. Contents are {(path, symbol): text}.

    A place that needs an allowance takes over the one of a place that is gone and had the same text. Each is used once, so a
    copy gets none.
    """
    result = dict(allowed)
    gone = sorted({key[:2] for key in allowed} - set(new_contents))
    for place in sorted({key[:2] for key in needed} - {key[:2] for key in allowed}):
        origin = next((old for old in gone if old_contents.get(old) == new_contents.get(place)), None)
        if origin:
            gone.remove(origin)
            for key in [key for key in result if key[:2] == origin]:
                result[(*place, key[2])] = result.pop(key)
    return result


def lowered(allowed, found, excepted=()):
    """The next baseline: never higher than the present one. Raises an error if the code needs more."""
    worse = [problem for problem in compare(allowed, found, excepted) if ', allowed ' in problem]
    if worse:
        raise ValueError('The baseline is never raised:\n' + '\n'.join(worse))
    return {key: min(value, allowed[key]) for key, value in found.items() if key in allowed}


def read_exceptions(text, today, ticket_exists):
    """(allowances, problems) of the list of exceptions."""
    allowances, problems = {}, []
    for number, entry in enumerate(json.loads(text), 1):
        name = f'exception {number} ({entry.get("path")} {entry.get("symbol")} {entry.get("metric")})'
        wrong = [field for field, kind in FIELDS.items() if not isinstance(entry.get(field), kind)
                 or (field != 'symbol' and not entry[field])]
        if wrong or set(entry) - set(FIELDS):
            problems.append(f'{name}: missing, empty or unknown fields: {sorted({*wrong, *(set(entry) - set(FIELDS))})}')
            continue
        if datetime.date.fromisoformat(entry['expires']) < today:
            problems.append(f'{name}: expired on {entry["expires"]}')
        if not ticket_exists(entry['ticket']):
            problems.append(f'{name}: there is no ticket {entry["ticket"]}')
        allowances[(entry['path'], entry['symbol'], entry['metric'])] = entry['value']
    return allowances, problems
