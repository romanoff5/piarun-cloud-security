"""Many scans with the new engine, for a failure that does not happen every time. No part of the normal tests:

gh workflow run targeted.yml -f check=tests -f tests="tests/engine_comparison/repeated_scans.py"
"""
import traceback
from unittest.mock import patch

import pytest

from ScoutSuite.core import console
from tests.default_output import SCANS
from tests.engine_choice import chosen


TIMES = 200


@pytest.mark.parametrize('scan', ['gcp', 'azure', 'messaging'])
def test_every_repetition_ends_alike(tmp_path_factory, scan):
    """The scanner writes an error to the log only, so the whole trace is kept here."""
    errors = []

    def keep(message, *_, **__):
        errors.append(f'{message}\n{traceback.format_exc()}')

    for number in range(TIMES):
        with chosen('piarun'), patch('ScoutSuite.__main__.print_exception', keep), \
                patch.object(console, 'print_exception', keep):
            run = SCANS[scan](tmp_path_factory.mktemp('scan'))
        assert (run.exit_code, errors) == (0, []), f'repetition {number}: exit code {run.exit_code}\n' + '\n'.join(errors)
        assert run.results_file() is not None, f'repetition {number} left no report'
