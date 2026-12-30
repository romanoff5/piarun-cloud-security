"""Lists that others draw conclusions from say in their Region whether they are whole (X-68)."""
import pytest

from tests.contract.aws_account import REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

LISTS = [('emr', 'emr:ListClusters', 'Clusters', 'clusters'), ('codebuild', 'codebuild:ListProjects', 'projects', 'build_projects'),
         ('awslambda', 'lambda:ListFunctions', 'Functions', 'functions')]


# The model of the SDK allows no empty list of projects. This one was deleted before its details were read.
SOME = {'projects': ['old']}
DETAILS = {'codebuild': {'codebuild:BatchGetProjects': {'projects': []}}}


def status(service, operation, answer, kind):
    found, gaps, _ = collect(service, {operation: answer, **DETAILS.get(service, {})})
    region = found['regions'][REGION]
    assert all(f'{kind}_inventory_status' not in vpc for vpc in region.get('vpcs', {}).values())
    return region.get(f'{kind}_inventory_status'), gaps


@pytest.mark.parametrize('service,operation,entries,kind', LISTS)
def test_a_list_without_resources_is_whole(service, operation, entries, kind):
    assert status(service, operation, {entries: SOME.get(entries, [])}, kind) == (None, [])


@pytest.mark.parametrize('service,operation,entries,kind', LISTS)
@pytest.mark.parametrize('problem', [denied(), error('Throttling'), error('InternalFailure')])
def test_a_list_that_was_not_read_is_not_whole(service, operation, entries, kind, problem):
    found, gaps = status(service, operation, problem, kind)
    assert found == 'failed' and [gap[3] for gap in gaps] == [REGION]


@pytest.mark.parametrize('service,operation,entries,kind', LISTS)
def test_a_list_without_its_second_page_is_not_whole(service, operation, entries, kind):
    token = {'emr': ('Marker', 'Marker'), 'codebuild': ('nextToken', 'nextToken'), 'awslambda': ('Marker', 'NextMarker')}[service]
    pages = paged(entries, token, *[SOME.get(entries, [])] * 2)
    found, gaps = status(service, operation, broken_later(pages, token[0], denied()), kind)
    assert found == 'failed' and [gap[3] for gap in gaps] == [REGION]
