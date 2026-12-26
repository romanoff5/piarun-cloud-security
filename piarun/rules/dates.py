"""Operators for dates. The present time comes from outside, so that the same input gives the same answer."""
from __future__ import annotations

import datetime
from typing import Any

from piarun.rules.answers import Undecided
from piarun.rules.reading import number_of, plain_text, text_of


UNITS = {'days': 86_400, 'hours': 3_600, 'minutes': 60, 'seconds': 1}
MONTH_FIRST = '%m/%d/%Y'


def _moment(value: Any) -> datetime.datetime:
    """ISO 8601. Without a time zone it is UTC."""
    if not isinstance(value, datetime.datetime):
        try:
            value = datetime.datetime.fromisoformat(plain_text(value, 'not a date').strip())
        except ValueError:
            raise Undecided('not a date') from None
    return value if value.tzinfo else value.replace(tzinfo=datetime.timezone.utc)


def _exceeded(value: Any, expected: Any, now: datetime.datetime) -> bool:
    if not isinstance(expected, (tuple, list)) or len(expected) != 2 or text_of(expected[1]) not in UNITS:
        raise Undecided('no number with a unit of time')
    passed = _moment(now) - _moment(value)
    whole = passed.days * 86_400 + passed.seconds  # Exact, unlike total_seconds().
    limit = number_of(expected[0]) * UNITS[text_of(expected[1])]
    return whole > limit or whole == limit and passed.microseconds > 0


def older_than(value: Any, expected: Any, now: datetime.datetime) -> bool:
    return _exceeded(value, expected, now)


def newer_than(value: Any, expected: Any, now: datetime.datetime) -> bool:
    return not _exceeded(value, expected, now)


def prior_to_date(value: Any, expected: Any) -> bool:
    try:
        limit: Any = datetime.datetime.strptime(text_of(expected), MONTH_FIRST)
    except ValueError:
        limit = expected
    return _moment(value) < _moment(limit)
