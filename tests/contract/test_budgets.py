"""The budgets hold for a small report, and a slow scanner is noticed. tools/verify_report_budgets.py checks all sizes."""
import time
from unittest.mock import patch

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.budgets import BUDGETS, SIZES, measure, over_budget


def slowed(seconds):
    """Every rule evaluation of the default engine starts with a pause."""
    evaluate = scanner.bridge.evaluate

    def slow(*args, **options):
        time.sleep(seconds)
        return evaluate(*args, **options)

    return patch.object(scanner.bridge, 'evaluate', slow)


def test_a_small_report_is_within_its_budget(tmp_path):
    measured = measure(300, tmp_path)
    assert set(measured) == {'evaluate', 'inherited', 'write', 'results', 'memory'}
    assert len(measured['evaluate']) == len(measured['inherited']) == 3 and min(measured['evaluate']) > 0 and min(measured['write']) > 0
    assert measured['results'][0] > 1 and measured['memory'][0] > 50
    measured.pop('memory')  # The test process has run other tests before.
    assert over_budget({300: measured}) == []


def test_a_deliberate_slowdown_is_over_budget(tmp_path):
    normal = {'evaluate': measure(300, tmp_path / 'normal', runs=1)['evaluate']}
    with patch.dict(BUDGETS[300], evaluate=normal['evaluate'][0] + 1):
        assert over_budget({300: normal}) == []
        with slowed(2):
            slow = {'evaluate': measure(300, tmp_path / 'slow', runs=1)['evaluate']}
        problem, = over_budget({300: slow})
    assert problem.startswith('300 resources: evaluate is ')


@pytest.mark.parametrize('seconds, problems', [([1, 1, 99], 0), ([1, 99, 99], 1)])
def test_one_slow_run_does_not_decide(seconds, problems):
    assert len(over_budget({300: {'evaluate': seconds}})) == problems


@pytest.mark.parametrize('largest, problems', [(4, 0), (16, 1)])
def test_work_that_grows_with_the_square_is_noticed(largest, problems):
    measured = {1500: {'evaluate': [1], 'write': [1]}, 6000: {'evaluate': [largest], 'write': [4]}}
    assert len(over_budget(measured)) == problems


@pytest.mark.parametrize('evaluate, problems', [(1, 0), (1.1, 1)])
def test_a_default_engine_that_is_slower_than_the_inherited_one_is_noticed(evaluate, problems):
    assert len(over_budget({300: {'evaluate': [evaluate], 'inherited': [1]}})) == problems


def test_every_size_has_every_budget():
    assert set(BUDGETS) == set(SIZES) and len({frozenset(limits) for limits in BUDGETS.values()}) == 1
