"""Small rule files, collected data and the finding that must come out. docs/pci/RULE-FORMAT.md explains them."""
import collections

ON = ({'enabled': True, 'level': 'danger'},)
SERVICES = {'svc': {
    'things': {'a': {'on': False, 'name': 'A', 'size': 1}, 'b': {'on': True, 'size': 2}, 'c': {'size': 3}},
    'rows': [{'on': False}, {'on': True}], 'names': ['p', 'q'], 'other': {'x': {'zone': 'Z'}}, 'chosen': 'a', 'nothing': {},
    'racks': {'r1': {'up': True, 'units': {'x': {'on': False}}}, 'r2': {'up': False, 'units': {'y': {'on': False}}}}}}
OFF = ['svc.things.id.on', 'false', '']
# rule: what differs from RULE. findings: {rule ID: values}. today: the same for the removed inherited engine if it differed.
RuleFileCase = collections.namedtuple(
    'RuleFileCase', 'name rule entries findings today disagreement', defaults=(ON, None, None, ''))
RULE = {'description': 'About _ARG_0_', 'rationale': 'Because', 'dashboard_name': 'Things', 'path': 'svc.things.id',
        'conditions': ['and', OFF]}


def _found(items, checked, unknown=(), **more):
    return {'items': list(items), 'checked_items': checked, 'undetermined_items': list(unknown), **more}


A_AND_UNKNOWN = _found(['svc.things.a'], 3, ['svc.things.c'])


def _conditions(name, conditions, items, checked=3, unknown=(), **more):
    return RuleFileCase(name, {'conditions': conditions}, findings={'example': _found(items, checked, unknown)}, **more)


RULE_FILE_CASES = [
    RuleFileCase('met is insecure, a missing value is unknown', {}, findings={'example': A_AND_UNKNOWN}),
    RuleFileCase('id_suffix is added to the item', {'id_suffix': 'on'},
                 findings={'example': _found(['svc.things.a.on'], 3, ['svc.things.c'])}),
    RuleFileCase('display_path does not change the item', {'display_path': 'svc.things'}, findings={'example': A_AND_UNKNOWN}),
    RuleFileCase('arguments fill texts and the rule ID', {'key': 'rule-_ARG_0_'}, (
        {'enabled': True, 'level': 'warning', 'args': ['One']}, {'enabled': True, 'level': 'danger', 'args': ['Two']}), {
            'rule-One': {**A_AND_UNKNOWN, 'description': 'About One', 'level': 'warning'},
            'rule-Two': {**A_AND_UNKNOWN, 'description': 'About Two', 'level': 'danger'}}),
    RuleFileCase('_STRIPDOTS_ takes dots out', {'key': 'rule-_STRIPDOTS_(_ARG_0_)'}, (
        {'enabled': True, 'level': 'danger', 'args': ['t2.nano']},), {'rule-t2nano': A_AND_UNKNOWN}),
    RuleFileCase('an entry that is not enabled gives no finding', {}, ({'enabled': False, 'level': 'danger'},), {}),
    RuleFileCase('id goes through a list by position', {
        'path': 'svc.rows.id', 'conditions': ['and', ['svc.rows.id.on', 'false', '']]},
                 findings={'example': _found(['svc.rows.0'], 2)}),
    RuleFileCase('this is the item itself', {'path': 'svc.names.id', 'conditions': ['and', ['this', 'equal', 'p']]},
                 findings={'example': _found(['svc.names.0'], 2)}),
    RuleFileCase('without id the path is one item', {
        'path': 'svc.names', 'conditions': ['and', ['this', 'containAtLeastOneOf', ['p']]]},
                 findings={'example': _found(['svc.names'], 1)}),
    RuleFileCase('id means the same object in rule and condition', {'path': 'svc.racks.id.units.id', 'conditions': [
        'and', ['svc.racks.id.up', 'true', ''], ['svc.racks.id.units.id.on', 'false', '']]},
                 findings={'example': _found(['svc.racks.r1.units.x'], 2)}),
    RuleFileCase('no object, nothing to evaluate', {'path': 'svc.nothing.id'}, findings={'example': _found([], 0)}),
    _conditions('a short path starts at the item', ['and', ['on', 'false', '']], ['svc.things.a'], unknown=['svc.things.c']),
    _conditions('a path that ends with a dot is the object', ['and', ['svc.things.id.', 'withKey', 'on']],
                ['svc.things.a', 'svc.things.b']),
    _conditions('a condition can look at another object', ['and', ['svc.other.x.zone', 'equal', 'Z'], OFF], ['svc.things.a'],
                unknown=['svc.things.c']),
    _conditions('_GET_VALUE_AT_ in a path', ['and', ['svc.things._GET_VALUE_AT_(svc.chosen).on', 'false', '']],
                ['svc.things.a', 'svc.things.b', 'svc.things.c']),
    _conditions('_GET_VALUE_AT_ as expected value',
                ['and', ['svc.things.id.size', 'equal', '_GET_VALUE_AT_(svc.things.id.size)']],
                ['svc.things.a', 'svc.things.b', 'svc.things.c']),
    _conditions('_ACCOUNT_ID_ is the assessed account', ['and', ['svc.things.id.size', 'notEqual', '_ACCOUNT_ID_']],
                ['svc.things.a', 'svc.things.b', 'svc.things.c']),
    _conditions('no condition is always met', [], ['svc.things.a', 'svc.things.b', 'svc.things.c']),
    _conditions('one deciding part is enough for "or"',
                ['or', OFF, ['svc.things.id.size', 'equal', '3']], ['svc.things.a', 'svc.things.c']),
    _conditions('one part that is not met is enough for "and"',
                ['and', OFF, ['svc.things.id.size', 'equal', '1']], ['svc.things.a']),
    _conditions('groups in groups',
                ['and', ['svc.things.id.size', 'lessThan', '3'], ['or', OFF, ['svc.things.id.size', 'equal', '2']]],
                ['svc.things.a', 'svc.things.b']),
    _conditions('an operator that nobody knows is unknown', ['and', ['on', 'nosuch', '']], [],
                unknown=['svc.things.a', 'svc.things.b', 'svc.things.c']),
    _conditions('"not" turns the answer, and unknown stays unknown', ['not', OFF], ['svc.things.b'], unknown=['svc.things.c'],
                today={'example': _found(['svc.things.a', 'svc.things.b', 'svc.things.c'], 3)}, disagreement='X-24'),
    _conditions('this with a field', ['and', ['this.on', 'false', '']], ['svc.things.a'], unknown=['svc.things.c'],
                today={'example': _found([], 3, ['svc.things.a', 'svc.things.b', 'svc.things.c'])}, disagreement='X-29'),
    RuleFileCase('a path that the results do not have is no empty inventory', {'path': 'svc.absent.id'},
                 findings={'example': _found([], 0, assessment_status='incomplete')},
                 today={'example': _found([], 0, assessment_status=None)}, disagreement='X-30'),
]
