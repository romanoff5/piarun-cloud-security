"""What two versions of one rule say about the same data: items, the finding in the report, and what an exception hides."""
import copy
import functools
import json

from ScoutSuite.core.exceptions import RuleExceptions
from ScoutSuite.core.item_identity import item_key
from tests.contract import aws_account
from tests.contract.rule_inventories import unclear
from tests.evidence_record import text_of
from tests.rule_comparison.versions import TEXTS, Difference
from tests.rule_data.accounts import collected, variants
from tests.rule_data.by_hand import CASES
from tests.rule_data.generated import cases_of, together
from tests.rule_data.judging import INSECURE, SECURE, UNKNOWN, ask, outcomes_of, quietly, seen_by_the_engine
from tests.rule_data.rule_files import Rules


NOTHING = 'nothing'  # The rule does not name this item.
LOST, BLURRED, HIDDEN = 'insecure is lost', 'insecure becomes unknown', 'unknown looks clean'
FOUND, UNSURE, OTHER = 'newly insecure', 'newly unknown', 'other item'
FINDING, EXCEPTED = 'finding', 'exception'
CLEAN = (SECURE, NOTHING)
# Texts of a rule, and what the report makes of them.
OF_TEXTS = (*TEXTS, 'title')


def kind_of(before, after):
    """What a changed outcome means for the reader of a report."""
    if before == INSECURE:
        return LOST if after in CLEAN else BLURRED
    if after == INSECURE:
        return FOUND
    if before == UNKNOWN:
        return HIDDEN
    return UNSURE if after == UNKNOWN else OTHER


def generated(rule, asked=None):
    """{case: services} from the conditions of one rule. asked: rules with the same set share the questions of a long file."""
    return together(rule, cases_of(rule, set() if asked is None else asked))


def without_an_answer(rule):
    """Data in which nobody can judge the rule, if the generator finds some."""
    tree = unclear(rule, lambda tree: UNKNOWN in ask(Rules('aws', (rule,)), tree)[0].items.values())
    return {} if tree is None else {'nobody can tell': tree}


def made_up(before, after, asked):
    """{case: services} from the conditions of both versions, and the shapes that conditions do not show.

    asked: two sets, one for each version, that all rules of a comparison share."""
    old, new = generated(before, asked[0]), generated(after, asked[1])
    return {**{f'before, {name}': data for name, data in old.items()},
            **{f'after, {name}': data for name, data in new.items() if data != old.get(name)},
            **without_an_answer(after), **CASES['aws'].get(after.file.removesuffix('.json'), {})}


@functools.cache
def of_account(name):
    """({variant: services}, gaps) of a synthetic scan."""
    with quietly():
        services, issues = collected('aws', name)
    return variants(services), sorted(issues, key=lambda issue: json.dumps(issue, sort_keys=True))


def moment_of_accounts():
    """The dates of the accounts count from here."""
    return aws_account.NOW


def _without_texts(value):
    if isinstance(value, dict):
        return {name: _without_texts(part) for name, part in value.items() if name not in OF_TEXTS}
    return [_without_texts(part) for part in value] if isinstance(value, list) else value


def _judged(one, services, issues):
    """({item: outcome}, the finding as the report has it, without texts and without what the clock decides)"""
    rule, = one.rules
    with seen_by_the_engine() as seen:
        text = text_of(one, services, issues).get(rule.id)
    finding = seen.get((rule.service, rule.id))
    return outcomes_of(finding) if finding else {}, _without_texts(json.loads(text)) if text else {}


def _excepted(finding, services, accepted):
    """What is left and what is excepted after an exceptions file with these entries."""
    finding = copy.deepcopy(finding)
    finding.setdefault('items', [])
    finding['item_keys'] = [item_key(services, item) or '' for item in finding['items']]
    RuleExceptions._apply(accepted, finding)
    return {name: finding.get(name) for name in ('items', 'excepted_items', 'uncertain_exceptions')}


def _accepted(finding, services):
    """The exceptions that a user saves for every flagged item: its path, and its path with a key if it has one."""
    keys = {item: item_key(services, item) for item in finding.get('items', [])}
    return [entry for item, key in keys.items() for entry in ((item, f'{item} {key}') if key else (item,))]


def _items(add, old, new):
    both = {item: (old.get(item, NOTHING), new.get(item, NOTHING)) for item in {**old, **new}}
    return [add(kind=kind_of(*said), item=item, before=said[0], after=said[1]) for item, said in both.items() if said[0] != said[1]]


def _parts(add, old, new):
    return [add(kind=FINDING, item=part, before=json.dumps(old.get(part)), after=json.dumps(new.get(part)))
            for part in sorted({*old, *new}) if old.get(part) != new.get(part)]


def _exceptions(add, services, old, new):
    accepted = _accepted(old, services)
    before, after = (_excepted(finding, services, accepted) for finding in (old, new))
    return [] if before == after else [add(kind=EXCEPTED, item='', before=json.dumps(before), after=json.dumps(after))]


def compare(name, before, after, cases, issues=()):
    """Differences between two versions of a rule, each a Rules with one rule. Other parts of a finding follow from its items,
    so they are only listed if all items are the same."""
    found = []
    for case, services in cases.items():
        add = functools.partial(Difference, rule=name, case=case)
        (old_items, old), (new_items, new) = _judged(before, services, issues), _judged(after, services, issues)
        found += _items(add, old_items, new_items) or _parts(add, old, new)
        found += _exceptions(add, services, old, new)
    return found


def said(one, cases):
    """The outcomes that a rule gave in these cases."""
    verdicts = (ask(one, services)[0] for services in cases.values())
    return {outcome for verdict in verdicts if verdict for outcome in verdict.items.values()}
