"""Collects IAM from an account that a test describes."""
from types import SimpleNamespace

import boto3

from piarun.providers.aws.facade.iam import IAMFacade
from piarun.providers.aws.resources.iam.base import IAM
from piarun.providers.run_context import get_current_run_context
from tests.contract.accounts.iam_api import credential_report, iam_answers, trust
from tests.contract.aws_account import REGION, SyntheticAccount
from tests.contract.aws_transport import connected
from tests.contract.test_aws_base import in_run

LAMBDA = trust({'Service': 'lambda.amazonaws.com'})


KINDS = ('users', 'groups', 'roles', 'policies')


def collect(answers=None, report=None, finalize=False, **entities):
    """(service, gaps, account). entities: those of KINDS, by name. answers: operations of IAM that answer in another way."""
    assert {*entities} <= {*KINDS}
    everything = {**iam_answers(*(entities.get(kind, {}) for kind in KINDS), support_role=False),
                  'iam:GetCredentialReport': credential_report(report or {}),
                  **{'iam:' + name: answer for name, answer in (answers or {}).items()}}
    account = SyntheticAccount(everything)

    async def action():
        facade = SimpleNamespace(iam=IAMFacade(boto3.Session('synthetic', 'synthetic', region_name=REGION)), partition='aws')
        service = IAM(facade)
        await service.fetch_all()
        if finalize:
            await service.finalize()
        account.messages = len(get_current_run_context().errors)  # A scan makes a gap from a message without one.
        return service

    with connected(account):
        service, gaps = in_run(action, 'iam')
    assert account.mistakes == []
    return service, [gap[:3] for gap in gaps if gap[2] != 'SecurityContactUnverified'], account


def by_name(resources):
    return {resource['name']: resource for resource in resources.values()}
