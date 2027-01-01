"""What the conditions of a rule say about one item."""
from __future__ import annotations

from collections.abc import Mapping
import datetime
from typing import Any

from piarun.rules.answers import Answer, Truth, Undecided, all_of, any_of, turned
from piarun.rules.conditions import Condition, Question
from piarun.rules.items import Item
from piarun.rules.operators import ask
from piarun.rules.paths import ACCOUNT, Path, Text


# These look into an object. All others compare a text or number, and an object is then meant by its name.
INTO_OBJECTS = frozenset((
    'null', 'notNull', 'empty', 'notEmpty', 'lengthLessThan', 'lengthMoreThan', 'lengthEqual', 'withKey', 'withoutKey',
    'withKeyCaseInsensitive', 'withoutKeyCaseInsensitive', 'openToEveryoneWith', 'containAction', 'notContainAction',
    'containAtLeastOneAction', 'containEveryAction', 'containActionBesides', 'isCrossAccount', 'isSameAccount', 'isAccountRoot',
    'allowsEveryone', 'allowsEveryRequest'))


def _expected(value: Any, item: Item) -> Any:
    """The expected value for this item. One that is a single path keeps its type."""
    if isinstance(value, tuple):
        return tuple(_expected(part, item) for part in value)
    if not isinstance(value, Text):
        return value
    if len(value.pieces) == 1 and isinstance(value.pieces[0], Path):
        return item.text_at(value.pieces[0])
    return value.filled(item.text_at).replace(ACCOUNT, item.account.account)


def _answer(question: Question, item: Item, now: datetime.datetime) -> Answer:
    try:
        value, expected = item.look(question.path), _expected(question.expected, item)
        if isinstance(value, Mapping) and question.operator not in INTO_OBJECTS:
            value = item.name_at(question.path) or value
    except Undecided as reason:
        return Answer(Truth.UNKNOWN, str(reason))
    return ask(question.operator, value, expected, now)


def decide(condition: Condition, item: Item, now: datetime.datetime) -> Answer:
    if isinstance(condition, Question):
        return _answer(condition, item, now)
    parts = (decide(part, item, now) for part in condition.parts)
    if condition.word == 'not':
        return turned(next(parts))
    return all_of(parts) if condition.word == 'and' else any_of(parts)
