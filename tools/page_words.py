"""Which words of a former page a page of piarun.report does not say at their place, for tools/verify_page_fields.py.

The new page may say more: words for values that are missing, entries that were hidden, names instead of numbers. What it may
leave out is listed here, for each type. Ticket 42 names and numbers these differences.
"""
from difflib import SequenceMatcher
import re

WORD = re.compile(r'[^\s,;:()]+')
# A button has a name instead of a hidden text. Pages without details have some now. A missing value has words of its own.
ANYWHERE = r'(?:Hide(?: group)?)?\s*(?:The report has no(?: details)?)?\s*(?:for this page\.)?|None|No date available'
NEVER_THERE = r'(?:ARN )?Bucket Account Network origin(?: Policy status Policy is public review not proof of access ' \
    'Detail collection complete)?'
DIFFERENCES = {
    r'external_attack_surface': r'Public IP/DNS|.*\b[Pp]ublic\b.*|Address|in|VPC|[\w.:-]+',
    r'acm\..*\.certificates': r'[A-Z_]+',
    r'awslambda\..*\.functions': r'Invalid Date',
    r'cloudformation\..*\.stacks': r'unknown\. AWS did|return the template or it|in|of it',
    r'cloudtrail\..*\.trails': r'/[\w-]+',
    r'cloudwatch\..*\.alarms': r'0',
    r'ec2\..*\.instances': r'Details|vpc-\w+',
    r'ec2\..*\.security_groups': r'Message(?: types)?|Default security groups should have no rules\.',
    r'elb\..*\.elbs': r'AdditionalAttributes\.0 \[object Object\]|1',
    r'iam\.(?:groups|roles|users)': r'0',
    r'iam\.permissions': r'(?:Action Permission Details|Permission)?(?:\{ "Bool" \{ "aws SecureTransport" "true" \} \})?'
                         r'(?: ?\[object Object\](?: Resources)?)*',
    r'inspector2\..*\.coverage': r'coverage',
    r'inspector2\..*\.members': r'4|4 .*for this page\.',
    r'kms\..*\.keys': r'name [\w-]+|0',
    r'rds\..*\.instances': r'Dbinstancestatus.*',
    r'redshift\..*\.parameter_groups': r'ARN',
    r'route53\..*\.domains': r"This domain's top-level domain TLD does not support domain locking\.",
    r's3\.advanced\.': NEVER_THERE + '|Policy is public review not proof of access',
    r's3\.buckets': r'(?:Groups|Roles|Users) name Policy name Condition\?',
    r'sagemaker\..*\.models': r'Container',
    r'ses\..*\.identities': r'domain',
    r'sqs\..*\.queues': r'Disabled',
    r'vpc\.': r"0|This network ACL is not the VPC's default NACL and is not associated with any existing VPC\.",
}


def _is_known(path, words):
    return re.fullmatch(ANYWHERE, words) or any(
        re.search(kind, path) and re.fullmatch(known, words) for kind, known in DIFFERENCES.items())


def lost_words(path, former, new):
    """Groups of words of the former page that the new page does not have there, without the known differences."""
    before, now = WORD.findall(former), WORD.findall(new)
    steps = SequenceMatcher(None, before, now, autojunk=False).get_opcodes()
    lost = (' '.join(before[start:end]) for step, start, end, *_ in steps if step in ('delete', 'replace'))
    return [words for words in lost if not _is_known(path, words)]
