"""Every operator of rule files by its name, and what it answers without a value (docs/pci/RULE-FORMAT.md)."""
from __future__ import annotations

from collections.abc import Callable, Mapping
import datetime
from typing import Any

from piarun.rules import actions, addresses, dates, limits, plain, policies, public, texts
from piarun.rules.answers import Answer, Truth, Undecided, answer_of
from piarun.rules.reading import is_missing


Operator = Callable[[Any, Any], bool]
# These say themselves what an absent value means.
ABOUT_ABSENCE: Mapping[str, Operator] = {
    'equal': plain.equal, 'notEqual': plain.not_equal, 'null': plain.is_null, 'notNull': plain.is_not_null}
# Met without a value, so that the item is reported and does not look clean.
MET_WITHOUT: Mapping[str, Operator] = {
    'notEmpty': plain.is_not_empty, 'notContainString': texts.not_contain_string, 'notMatch': texts.not_matches,
    'containNoneOf': texts.contain_none_of}
UNKNOWN_WITHOUT: Mapping[str, Operator] = {
    'true': plain.is_true, 'false': plain.is_false, 'notTrue': plain.is_false, 'empty': plain.is_empty,
    'lessThan': plain.less_than, 'lessOrEqual': plain.less_or_equal, 'moreThan': plain.more_than,
    'moreOrEqual': plain.more_or_equal, 'lengthLessThan': plain.length_less_than, 'lengthMoreThan': plain.length_more_than,
    'lengthEqual': plain.length_equal,
    'containString': texts.contain_string, 'match': texts.matches, 'matchInList': texts.match_in_list,
    'containAtLeastOneMatching': texts.match_in_list, 'containAtLeastOneOf': texts.contain_one_of,
    'containAtLeastOneDifferentFrom': texts.contain_other_than, 'withKey': texts.with_key, 'withoutKey': texts.without_key,
    'withKeyCaseInsensitive': texts.with_key_in_any_case, 'withoutKeyCaseInsensitive': texts.without_key_in_any_case,
    'priorToDate': dates.prior_to_date,
    'inSubnets': addresses.in_subnets, 'notInSubnets': addresses.not_in_subnets,
    'isSubnetRange': addresses.is_subnet_range, 'isPrivateSubnet': addresses.is_private_subnet,
    'isPublicSubnet': addresses.is_public_subnet, 'openToEveryoneWith': addresses.open_to_everyone_with,
    'portsInPortList': addresses.ports_in_port_list,
    'containAction': actions.contain_action, 'notContainAction': actions.not_contain_action,
    'containAtLeastOneAction': actions.contain_one_action, 'containEveryAction': actions.contain_every_action,
    'containActionBesides': actions.contain_action_besides,
    'isCrossAccount': policies.is_cross_account, 'isSameAccount': policies.is_same_account,
    'isAccountRoot': policies.is_account_root, 'allowsEveryone': public.allows_everyone,
    'allowsEveryRequest': limits.allows_every_request}
SINCE: Mapping[str, Callable[[Any, Any, datetime.datetime], bool]] = {
    'olderThan': dates.older_than, 'newerThan': dates.newer_than}
KNOWN = frozenset((*ABOUT_ABSENCE, *MET_WITHOUT, *UNKNOWN_WITHOUT, *SINCE))


def _holds(name: str, value: Any, expected: Any, now: datetime.datetime) -> bool:
    if name in ABOUT_ABSENCE:
        return ABOUT_ABSENCE[name](value, expected)
    if is_missing(value):
        if name in MET_WITHOUT:
            return True
        raise Undecided('no value')
    if name in SINCE:
        return SINCE[name](value, expected, now)
    return (MET_WITHOUT.get(name) or UNKNOWN_WITHOUT[name])(value, expected)


def ask(name: str, value: Any, expected: Any, now: datetime.datetime) -> Answer:
    """The answer of an operator. now: the time of the scan. An operator that nobody knows is unknown."""
    if name not in KNOWN:
        return Answer(Truth.UNKNOWN, 'an operator that nobody knows')
    try:
        return answer_of(_holds(name, value, expected, now))
    except Undecided as reason:
        return Answer(Truth.UNKNOWN, str(reason))
