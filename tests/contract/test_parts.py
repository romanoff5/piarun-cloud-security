"""The contracts between provider, rules, engine and report: small fakes keep them, and damaged ones are noticed."""
import ast
import asyncio
import contextlib
from pathlib import Path
import typing

import pytest

from piarun.engine import Engine
from piarun.model import Gap, GapStatus, Inventory, Outcome, Resource, ResourceRef, Results, Run
from piarun.providers import Provider, Selection
from piarun.report import Report
from piarun.rules import Rule
from tests.contract import broken_fakes as broken
from tests.contract.engine_suite import engine_problems
from tests.contract.fakes import AnyInstanceRule, FakeCloud, FakeEngine, FakeProvider, FakeReport, VersioningRule
from tests.contract.model_samples import ACCOUNT, gap, place
from tests.contract.provider_suite import provider_problems
from tests.contract.report_suite import report_problems
from tests.contract.rule_suite import RuleCase, rule_problems


def thing(service='s3', **properties):
    return Resource(ResourceRef(place(service), 'things', 'plain'), properties=properties)


VERSIONING = {Outcome.SECURE: Inventory((thing(versioning=True),)), Outcome.INSECURE: Inventory((thing(versioning=False),)),
              Outcome.UNKNOWN: Inventory((thing(),))}
INSTANCES = {Outcome.SECURE: Inventory((thing('ec2'),)), Outcome.INSECURE: Inventory(),
             Outcome.UNKNOWN: Inventory(gaps=(gap('ec2'),))}


def cloud_and(provider):
    def make():
        cloud = FakeCloud()
        return provider(cloud), cloud

    return make


SUITES = {Provider: lambda wrap: provider_problems(cloud_and(lambda cloud: wrap(FakeProvider(cloud)))),
          Engine: lambda wrap: engine_problems(wrap(FakeEngine())), Report: lambda wrap: report_problems(wrap(FakeReport())),
          Rule: lambda wrap: rule_problems(RuleCase(wrap(VersioningRule()), VERSIONING))}


@pytest.mark.parametrize('contract', SUITES)
def test_the_fakes_keep_their_contracts(contract):
    assert SUITES[contract](lambda part: part) == []


def test_a_rule_about_the_account_keeps_the_contract():
    assert rule_problems(RuleCase(AnyInstanceRule(), INSTANCES)) == []


class Without:
    """A part that lacks one member of its contract."""

    def __init__(self, part, name):
        self.__dict__.update(_part=part, _name=name)

    def __getattr__(self, name):
        if name == self._name:
            raise AttributeError(name)
        return getattr(self._part, name)


@pytest.mark.parametrize('contract, member', [
    (contract, member) for contract in SUITES for member in sorted(typing.get_protocol_members(contract))])
def test_no_contract_has_a_member_that_no_check_uses(contract, member):
    assert SUITES[contract](lambda part: part) == []
    assert SUITES[contract](lambda part: Without(part, member))


@pytest.mark.parametrize('provider, noticed', [
    (broken.SwallowsRefusal, 'a refused request is a gap of its service'),
    (broken.EndsWithError, 'an error is a gap of its service: RuntimeError: synthetic'),
    (broken.IgnoresCancellation, 'ends when it is cancelled'), (broken.LeavesRequests, 'leaves no request behind'),
    (broken.WithoutLimit, 'limits parallel requests'), (broken.ReadsEverything, 'reads the selection only')])
def test_a_broken_provider_is_noticed(provider, noticed):
    assert noticed in provider_problems(cloud_and(provider))


@pytest.mark.parametrize('engine, noticed', [
    (broken.RandomOrder, 'the same input gives the same output'),
    (broken.StopsAtError, 'an error in a rule is an unknown item, and the others stay: RuntimeError'),
    (broken.DropsErrors, 'an error in a rule is an unknown item, and the others stay'),
    (broken.QuotesErrors, 'no message of an error in the evidence'),
    (broken.HidesGaps, 'findings name the gaps of their service'),
    (broken.ForgetsService, 'a rule can ask about the service beside its resources'),
    (broken.ForgetsGapsOfRules, 'a gap that a rule names makes its finding incomplete')])
def test_a_broken_engine_is_noticed(engine, noticed):
    assert any(problem.startswith(noticed) for problem in engine_problems(engine()))


@pytest.mark.parametrize('rule, noticed', [
    (broken.MissingIsSecure, 'decides as expected'), (broken.WithoutEvidence, 'every item has evidence'),
    (broken.AboutOthers, 'every item belongs to its subject')])
def test_a_broken_rule_is_noticed(rule, noticed):
    assert noticed in rule_problems(RuleCase(rule(), VERSIONING))
    assert 'has a case for unknown' in rule_problems(RuleCase(VersioningRule(), {Outcome.SECURE: VERSIONING[Outcome.SECURE]}))


@pytest.mark.parametrize('report, noticed', [
    (broken.HidesUnknown, 'shows flagged items, unknown items and gaps'),
    (broken.WritesMore, 'writes the files it names, and no others'),
    (broken.HidesFailure, 'a report that cannot be written fails openly')])
def test_a_broken_report_is_noticed(report, noticed):
    assert any(problem.startswith(noticed) for problem in report_problems(report()))


def scan(cloud, folder, services=('s3', 'ec2')):
    async def collect():
        async with contextlib.aclosing(FakeProvider(cloud).collect(Selection(frozenset(services)), 2)) as stream:
            return Inventory.of([part async for part in stream])

    inventory = asyncio.run(collect())
    findings = FakeEngine().evaluate(ACCOUNT, inventory, [VersioningRule(), AnyInstanceRule()])
    results = Results(ACCOUNT, Run('', '1', 'fake'), services, inventory, findings)
    return results, FakeReport().write(results, folder)


def test_the_whole_path_from_provider_to_report(tmp_path):
    results, (path,) = scan(FakeCloud(), tmp_path)
    assert {found.rule_id: found.status.value for found in results.findings} == {
        'ec2-no-instance': 'review', 's3-bucket-no-versioning': 'flagged'}
    assert '"insecure", "plain", "versioning"' in path.read_text(encoding='utf-8')


def test_a_refused_service_is_incomplete_up_to_the_report(tmp_path):
    cloud = FakeCloud()
    cloud.refused = {'s3'}
    results, (path,) = scan(cloud, tmp_path)
    assert results.inventory.gaps == (Gap(place('s3'), GapStatus.DENIED, 'PermissionError'),) and not results.is_complete
    assert '"s3-bucket-no-versioning", "incomplete"' in path.read_text(encoding='utf-8')


def test_the_parts_run_without_the_scanner():
    for name in ('fakes', 'broken_fakes', 'model_samples', 'suite', *(f'{part}_suite' for part in (
            'provider', 'rule', 'engine', 'report'))):
        tree = ast.parse((Path(__file__).parent / f'{name}.py').read_text(encoding='utf-8'))
        modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        assert not modules & {'tests.contract', 'tests.contract.adapter_current'}, name
