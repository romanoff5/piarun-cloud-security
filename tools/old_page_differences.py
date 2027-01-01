"""How the text of a resource page of piarun.report may differ from the former page, for tools/verify_old_pages.py.

Each entry is a visible difference that ticket 42 names. For the types of EXACT, everything else has to be the same, character
by character. All others say more than before, so tools/page_words.py looks for the words that they lost.
"""
import re

from piarun.report.resource_types import read_declarations
from tools.page_words import lost_words

# The former pages left a place without a value empty, or said "None". The words for it have checks of their own in
# tools/resource_page_checks.py and tools/storage_page_checks.py.
NO_VALUE = re.compile(r' (?:None|Not in the results|\(empty(?: list)?\))(?=[ ,;]|$)')
# One section more, and a button with a name instead of a hidden text.
ONLY_NEW, ONLY_FORMER = re.compile(r' All fields Details(?= |$)'), re.compile(r' Hide group(?= )')
GRANTS = 'an IAM policy for this bucket'
# {end of the type: [(text of the former page, text of the new one)]}. The first one is replaced by the second one.
OF_A_TYPE = {
    'redshift.regions.id.parameter_groups': [(r' ARN:(?= [\w.]+: )(?! arn:)', '')],
    'redshift.regions.id.security_groups': [(r'\(AWS account ID \)', '(AWS account ID)')],
    's3.buckets': [
        (r'Bucket ACLs (?=List Upload/Delete View Permissions Edit Permissions)', 'Bucket ACLs Grantee '),
        (rf'({GRANTS}) (?:Groups|Roles|Users) name Policy name Condition\?', r'\1')],
}
OF_A_NEW_TYPE = {
    'redshift.regions.id.security_groups': [(r'\(AWS account ID [^)]+\)', '(AWS account ID)')],
    's3.buckets': [
        (r'^Show all \d+ ', 'Show all '), (r' [✓✗](?= |$)', ''),
        (rf'({GRANTS}) (?:Groups|Roles|Users) name Policy name Condition\?', r'\1')],
}


# The types of steps 2 to 4 of the ticket.
EXACT = ('sqs.regions.id.queues', 'sns.regions.id.topics', 'ec2.regions.id.snapshots', 's3.buckets', 'dynamodb.regions.id.tables',
         'elasticache.regions.', 'rds.regions.id.vpcs.id.', 'rds.regions.id.parameter_groups', 'rds.regions.id.security_groups',
         'redshift.regions.')


def _pattern(path):
    return path.replace('.', r'\.').replace(r'\.id\.', r'\..+\.')


# The addresses of the types with a declaration.
DRAWN_BY_PIARUN = re.compile('|'.join(map(_pattern, read_declarations()['aws'])))


def _without(text, address, replaced):
    for path, pairs in replaced.items():
        if re.search(_pattern(path), address):
            for found, instead in pairs:
                text = re.sub(found, instead, text)
    return re.sub(r'\s+(?=[,;])', '', re.sub(r'\s+', ' ', NO_VALUE.sub('', text))).strip()


def comparable(address, former, new):
    """The texts of both pages without the differences that the ticket names. For most types: the lost words, and nothing."""
    if not any(re.search(_pattern(f'services.{path}'), address) for path in EXACT):
        return ' | '.join(lost_words(address, former, new)), ''
    return _without(ONLY_FORMER.sub('', former), address, OF_A_TYPE), _without(ONLY_NEW.sub('', new), address, OF_A_NEW_TYPE)
