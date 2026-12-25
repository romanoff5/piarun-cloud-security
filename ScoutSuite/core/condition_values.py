"""Find the values that a condition compares."""
import re


re_get_value_at = re.compile(r'_GET_VALUE_AT_\((.*?)\)')
re_nested_get_value_at = re.compile(r'_GET_VALUE_AT_\(.*')


def resolve_condition(all_info, current_path, condition):
    """(value, operator, expected) of a condition, which is written as "path to value", "type of test", "value(s) for test"."""
    # Fixes circular dependency
    from ScoutSuite.providers.base.configs.browser import get_value_at

    path_to_value, test_name, test_values = condition
    target_obj = get_value_at(all_info, current_path, fix_path_string(all_info, current_path, path_to_value))
    if type(test_values) != list and type(test_values) != dict:
        dynamic_value = re_get_value_at.match(test_values)
        if dynamic_value:
            test_values = get_value_at(all_info, current_path, dynamic_value.groups()[0], True)
    return target_obj, test_name, test_values


def fix_path_string(all_info, current_path, path_to_value):
    # Fixes circular dependency
    from ScoutSuite.providers.base.configs.browser import get_value_at
    # handle nested _GET_VALUE_AT_...
    while True:
        dynamic_path = re_get_value_at.findall(path_to_value)
        if len(dynamic_path) == 0:
            break
        for dp in dynamic_path:
            tmp = dp
            while True:
                nested = re_nested_get_value_at.findall(tmp)
                if len(nested) == 0:
                    break
                tmp = nested[0].replace('_GET_VALUE_AT_(', '', 1)
            dv = get_value_at(all_info, current_path, tmp)
            # Numbers are legitimate path parts; a missing value must still fail instead of matching.
            path_to_value = path_to_value.replace('_GET_VALUE_AT_(%s)' % tmp, str(dv) if type(dv) is int else dv)
    return path_to_value
