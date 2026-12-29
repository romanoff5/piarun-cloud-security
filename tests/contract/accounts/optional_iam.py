"""IAM for rules that the default ruleset does not enable: a careful account, and one resource for each mistake.

Here an identity may only assume named roles. Whoever may do anything else directly is a mistake.
"""
from tests.contract.accounts.iam_api import arn, credential_report, document, iam_answers, trust
from tests.contract.aws_account import OTHER_ACCOUNT, days_ago


SERVICES = ('iam',)
ONE_ROLE = document({'Action': 'sts:AssumeRole', 'Resource': arn('role', 'batch')})
MORE = document({'Action': ['sts:AssumeRole', 's3:GetObject'], 'Resource': '*'})
READING, ALL_BUT_IAM = document({}), document({'NotAction': 'iam:*', 'Resource': '*'})
PARTNER, LAMBDA = {'AWS': f'arn:aws:iam::{OTHER_ACCOUNT}:root'}, {'Service': 'lambda.amazonaws.com'}


def _trust(**more):
    return {'trust': trust(PARTNER, **more)}


def _with_mfa(value):
    return _trust(Condition={'Bool': {'aws:MultiFactorAuthPresent': value}})


GOOD_USERS = {'worker': {'inline': {'p': ONE_ROLE}}, 'keyused': {'keys': [('Active', 10)]}}
BAD_USERS = {'userreads': {'inline': {'p': READING}}, 'keyunused': {'keys': [('Active', 10)]}}
GOOD_GROUPS, BAD_GROUPS = {'staff': {'inline': {'p': ONE_ROLE}}}, {'groupreads': {'inline': {'p': MORE}}}
GOOD_ROLES = {'withmfa': _with_mfa('true'), 'batch': {'trust': trust(LAMBDA), 'inline': {'p': ONE_ROLE}}}
BAD_ROLES = {'nomfa': _trust(), 'mfafalse': _with_mfa('false'),
             'onlyid': _trust(Condition={'StringEquals': {'sts:ExternalId': 'synthetic'}}),
             'rolereads': {'trust': trust(LAMBDA), 'inline': {'p': ALL_BUT_IAM}}}
GOOD_POLICIES = {'assumer': {'document': ONE_ROLE},
                 'guard': {'document': document({'Effect': 'Deny', 'Action': 'iam:DeleteUser', 'Resource': '*'})}}
BAD_POLICIES = {'reader': {'document': READING}, 'allbut': {'document': ALL_BUT_IAM}}
CHARACTERS = ('RequireSymbols', 'RequireNumbers', 'RequireUppercaseCharacters', 'RequireLowercaseCharacters')
USED = {'access_key_1_active': 'true', 'access_key_1_last_used_date': days_ago(5).isoformat()}
GOOD_REPORT, BAD_REPORT = {'keyused': USED}, {'keyunused': {'access_key_1_active': 'true'}}


def _account(identities, policies, report, required):
    passwords = {'MinimumPasswordLength': 14, 'ExpirePasswords': False, **dict.fromkeys(CHARACTERS, required)}
    return {**iam_answers(*identities, policies, support_role=False),
            'iam:GetCredentialReport': credential_report(report),
            'iam:GetAccountPasswordPolicy': {'PasswordPolicy': passwords}}


def good():
    return _account((GOOD_USERS, GOOD_GROUPS, GOOD_ROLES), GOOD_POLICIES, GOOD_REPORT, True)


def bad():
    return _account(({**GOOD_USERS, **BAD_USERS}, {**GOOD_GROUPS, **BAD_GROUPS}, {**GOOD_ROLES, **BAD_ROLES}),
                    {**GOOD_POLICIES, **BAD_POLICIES}, {**GOOD_REPORT, **BAD_REPORT}, False)
