"""Isolated argument handoff for the existing Kubernetes session contract."""

import argparse
import asyncio
from dataclasses import replace
from pathlib import Path

import pytest

from piarun.providers.kubernetes.session import open_session
from tests.test_pci_10a_auth_config import ORIGIN, TARGET, config, reject, serialized
from tests.test_pci_10a_discovery import SyntheticSdk


@pytest.fixture
def parser():
    command = argparse.ArgumentParser(prog='scout kubernetes', allow_abbrev=False)
    command.add_argument('--config-file', required=True)
    command.add_argument('--context', required=True)
    command.add_argument('--do-not-persist-config', action='store_true')
    return command


@pytest.mark.parametrize('arguments', ([], ['--config-file', 'synthetic.yaml'], ['--context', TARGET.context]))
def test_candidate_requires_explicit_file_and_context(parser, arguments):
    with pytest.raises(SystemExit) as error:
        parser.parse_args(arguments)
    assert error.value.code == 2


@pytest.mark.parametrize('flags', ([], ['--do-not-persist-config']))
def test_explicit_config_handoff_keeps_config_and_connector_untouched(parser, config, monkeypatch, tmp_path, flags):
    path = tmp_path / 'fixture.yaml'
    before = serialized(config)
    path.write_bytes(before)
    options = parser.parse_args(['--config-file', str(path), '--context', TARGET.context, *flags])
    sdk = SyntheticSdk({})
    monkeypatch.setattr('piarun.providers.kubernetes.transport._open_client', lambda *_: sdk)

    async def open_selected():
        selection = replace(TARGET, context=options.context)
        async with open_session(selection, Path(options.config_file).read_bytes()) as session:
            assert session.account.account == TARGET.account_id

    asyncio.run(open_selected())
    assert options.config_file == str(path) and options.do_not_persist_config is bool(flags)
    assert path.read_bytes() == before and not sdk.calls
    sdk.close.assert_awaited_once()


@pytest.mark.parametrize('case', (
    pytest.param(('missing', ORIGIN, 'unknown_context'), id='missing-context'),
    pytest.param((TARGET.context, 'https://other.invalid', 'cluster_mismatch'), id='different-origin'),
))
def test_candidate_context_must_match_the_operator_approved_target(parser, config, monkeypatch, case):
    context, origin, error = case
    options = parser.parse_args(['--config-file', 'fixture.yaml', '--context', context])
    target = replace(TARGET, context=options.context, origin=origin)
    reject(monkeypatch, serialized(config), error, target)
