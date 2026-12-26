"""Every rule file with data that was made for it, one rule at a time."""
from tests.engine_comparison.accounts import turned
from tests.engine_comparison.by_hand import CASES
from tests.engine_comparison.differences import differences, side_by_side
from tests.engine_comparison.generated import cases_of, together
from tests.engine_comparison.judging import FAILED, ask_new, ask_today


def refused(service):
    return [{'status': 'denied', 'scope': service, 'reason_code': 'AccessDenied'}]


def _judged(rule, services, issues=()):
    return ask_today(rule, services, issues)[0], ask_new(rule, services, issues)[0]


def _has_error(verdict):
    return verdict is not None and FAILED in dict(verdict.items.values())


def _joined(one, name, services, cases):
    """(case, verdicts) of several cases that are one service, and of the same in turned order if that changes anything."""
    judged = _judged(one, services)
    if not _has_error(judged[0]):
        again = _judged(one, turned(services))
        return [(name, *judged)] + ([] if again == judged else [(f'{name}-in-turned-order', *again)])
    inside, path = services, one.new[0].path
    for part in path[:path.index('id')]:
        inside = inside[part]
    return [(case, *_judged(one, cases[case])) for case in inside]


def _without_access(one, everything_wrong):
    """What a rule says if nothing, or only a part, could be collected."""
    service = one.new[0].service
    yield 'nothing-collected', *_judged(one, {service: {}})
    yield 'without-access', *_judged(one, {service: {}}, refused(service))
    if everything_wrong is not None:
        yield 'access-to-a-part', *_judged(one, everything_wrong, refused(service))


def judge_rule(one, name, tried, wrong_types=False):
    """(number of cases, [(case, verdict of today's engine, verdict of piarun)]). one: Rules with one rule."""
    cases = {**cases_of(one.new[0], tried, wrong_types), **CASES.get(one.provider, {}).get(name, {})}
    judged = [*_without_access(one, cases.get('everything-wrong'))]
    for case, services in together(one.new[0], cases).items():
        judged += _joined(one, case, services, cases) if case not in cases else [(case, *_judged(one, services))]
    return len(cases) + 3, judged


def compare(name, judged):
    """(differences, outcomes that both engines gave to the same item) of one rule."""
    found, agreed = [], set()
    for case, old, new in judged:
        found += differences(name, case, old, new)
        if old and new:
            agreed |= {before[0] for before, after in side_by_side(old, new).values() if before == after}
    return found, agreed
