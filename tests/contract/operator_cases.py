"""What each operator of a rule file answers, as docs/pci/RULE-FORMAT.md says. Data only; knows no engine."""
import collections

MET, NOT_MET, UNKNOWN = 'met', 'not met', 'unknown'
MISSING = None
VARIES = 'depends on the time of day'
# today: the answer of the inherited engine, which ticket 100 removed, if it was another one. disagreement: its number in DISAGREEMENTS.md.
OperatorCase = collections.namedtuple('OperatorCase', 'operator expected value outcome today disagreement')
Other = collections.namedtuple('Other', 'outcome today disagreement')

ACCOUNT, ELSEWHERE = '111111111111', '222222222222'
ROOT = f'arn:aws:iam::{ACCOUNT}:root'
OTHER_ROOT = f'arn:aws:iam::{ELSEWHERE}:root'
HALVES = ['0.0.0.0/1', '128.0.0.0/1']
ALLOW = {'Effect': 'Allow', 'Principal': '*', 'Action': 's3:GetObject'}
SAFE, LOOSE = 'X-27', 'X-29'


def _actions(**statement):
    return {'Effect': 'Allow', **statement}


_VALUES = {
    ('equal', 'Enabled'): [('Enabled', MET), ('enabled', NOT_MET), ('', NOT_MET), (7, NOT_MET),
                           (['Enabled'], NOT_MET), (MISSING, UNKNOWN)],
    ('equal', '0'): [(0, MET), ('0', MET), (False, NOT_MET), ([], NOT_MET), (MISSING, UNKNOWN)],
    ('equal', 'True'): [(True, MET), ('True', MET), (False, NOT_MET), (1, NOT_MET)],
    ('equal', '[]'): [([], MET), ([1], NOT_MET), ({}, NOT_MET)],
    ('equal', 'None'): [(MISSING, MET), ('None', MET), ('', NOT_MET)],
    ('notEqual', 'Enabled'): [('Enabled', NOT_MET), ('Disabled', MET), (['Enabled'], MET), (MISSING, MET)],
    ('notEqual', 'None'): [(MISSING, NOT_MET), ('x', MET)],
    ('true', ''): [(True, MET), ('true', MET), ('TRUE', MET), (False, NOT_MET), ('False', NOT_MET), (1, UNKNOWN),
                   ('yes', UNKNOWN),
                   ([], UNKNOWN), (MISSING, UNKNOWN)],
    ('false', ''): [(False, MET), ('false', MET), (True, NOT_MET), (0, UNKNOWN), ('', UNKNOWN), (MISSING, UNKNOWN)],
    ('notTrue', ''): [(False, MET), ('false', MET), (True, NOT_MET), ('true', NOT_MET), (0, UNKNOWN), (MISSING, UNKNOWN)],
    ('null', ''): [(MISSING, MET), ('None', MET), ('', NOT_MET), (0, NOT_MET), ([], NOT_MET), ('null', NOT_MET)],
    ('notNull', ''): [(MISSING, NOT_MET), ('None', NOT_MET), ('', MET), (0, MET), ([], MET)],
    ('empty', ''): [([], MET), ({}, MET), ([None], MET), (['a'], NOT_MET), ({'a': 1}, NOT_MET), ('a', NOT_MET),
                    (MISSING, Other(UNKNOWN, NOT_MET, SAFE))],
    ('notEmpty', ''): [([], NOT_MET), ({}, NOT_MET), ([None], NOT_MET), (['a'], MET), ('a', MET), (MISSING, MET)],
}
_NUMBERS = {
    ('lessThan', '5'): [(4, MET), ('4', MET), (4.9, MET), (5, NOT_MET), (6, NOT_MET), ('many', UNKNOWN),
                        ([], UNKNOWN), (MISSING, UNKNOWN),
                        ('4.9', Other(MET, UNKNOWN, LOOSE)), (True, Other(UNKNOWN, MET, LOOSE))],
    ('lessOrEqual', '5'): [(5, MET), (4, MET), (6, NOT_MET), ('x', UNKNOWN), (MISSING, UNKNOWN)],
    ('moreThan', '5'): [(6, MET), ('6', MET), (5, NOT_MET), (4, NOT_MET), ('x', UNKNOWN), ({}, UNKNOWN), (MISSING, UNKNOWN),
                        (False, Other(UNKNOWN, NOT_MET, LOOSE))],
    ('moreOrEqual', '5'): [(5, MET), (6, MET), (4, NOT_MET), ('x', UNKNOWN), (MISSING, UNKNOWN)],
    ('moreThan', 'x'): [(7, UNKNOWN)],
    ('lengthLessThan', '2'): [([1], MET), ([], MET), ([1, 2], NOT_MET), ({'a': 1}, MET), (7, UNKNOWN), (MISSING, UNKNOWN)],
    ('lengthMoreThan', '1'): [([1, 2], MET), ([1], NOT_MET), ([], NOT_MET), ({'a': 1, 'b': 2}, MET), ('abc', MET),
                              (True, UNKNOWN),
                              (MISSING, UNKNOWN)],
    ('lengthEqual', '1'): [([1], MET), ([], NOT_MET), ({'a': 1}, MET), (7, UNKNOWN), (MISSING, UNKNOWN)],
}
_TEXTS_AND_LISTS = {
    ('containString', 'ab'): [('xaby', MET), ('xyz', NOT_MET), (['ab'], MET), ('', NOT_MET), (MISSING, UNKNOWN)],
    ('containString', "'Type': 'redirect'"): [([{'Type': 'redirect'}], MET), ([{'Type': 'forward'}], NOT_MET)],
    ('notContainString', 'ab'): [('xyz', MET), ('xaby', NOT_MET), (['ab'], NOT_MET), (MISSING, MET)],
    ('match', 'ab.*'): [('abc', MET), ('ab', MET), ('xab', NOT_MET), (MISSING, UNKNOWN)],
    ('match', 'ab'): [('abc', MET)],
    ('match', ('x', 'ab')): [('abc', MET), ('c', NOT_MET)],
    ('match', '.*sg-1.*'): [([{'GroupId': 'sg-1'}], MET), ([], NOT_MET)],
    ('notMatch', 'ab.*'): [('abc', NOT_MET), ('xab', MET), (MISSING, MET)],
    ('matchInList', 'ab.*'): [(['x', 'abc'], MET), ('abc', MET), (['x'], NOT_MET), ([], NOT_MET), (7, UNKNOWN),
                              (MISSING, UNKNOWN)],
    ('containAtLeastOneMatching', 'ab.*'): [(['x', 'abc'], MET), ('abc', MET),
                                            (['xab'], NOT_MET), ([], NOT_MET), (7, UNKNOWN),
                                            (MISSING, UNKNOWN)],
    ('containAtLeastOneOf', ('a', 'b')): [(['x', 'b'], MET), ('a', MET), (['x'], NOT_MET), ([], NOT_MET),
                                          ('ab', NOT_MET), (MISSING, UNKNOWN)],
    ('containAtLeastOneOf', '7'): [([7], MET), (7, MET), ([70], NOT_MET)],
    ('containNoneOf', ('a', 'b')): [(['x'], MET), ([], MET), (['x', 'b'], NOT_MET), ('a', NOT_MET), (MISSING, MET)],
    ('containAtLeastOneDifferentFrom', ('a', 'b')): [(['a', 'x'], MET), ('x', MET), (['a', 'b'], NOT_MET),
                                                     ([], NOT_MET), ('', NOT_MET),
                                                     (MISSING, UNKNOWN)],
    ('withKey', 'a'): [({'a': None}, MET), ({'b': 1}, NOT_MET), ({'A': 1}, NOT_MET), (['a'], MET), ('*', NOT_MET),
                       (7, UNKNOWN),
                       (MISSING, UNKNOWN), ('abc', Other(NOT_MET, MET, LOOSE))],
    ('withoutKey', 'a'): [({'a': None}, NOT_MET), ({'b': 1}, MET), ({}, MET), ('*', MET), (7, UNKNOWN), (MISSING, UNKNOWN)],
    ('withKeyCaseInsensitive', 'AWS'): [({'aws': 1}, MET), ({'Service': 1}, NOT_MET), ('*', NOT_MET), (7, UNKNOWN),
                                        (MISSING, UNKNOWN)],
    ('withoutKeyCaseInsensitive', 'AWS'): [({'aws': 1}, NOT_MET), ({'Service': 1}, MET), (7, UNKNOWN), (MISSING, UNKNOWN)],
}
_DATES_AND_ADDRESSES = {
    ('olderThan', ('90', 'days')): [('2001-01-01', MET), ('2001-01-01T00:00:00Z', MET), ('2001-01-01 00:00:00+02:00', MET),
                                    ('2999-01-01', NOT_MET), ('no_information', UNKNOWN), ('2001-13-45', UNKNOWN),
                                    (MISSING, UNKNOWN),
                                    (7, Other(UNKNOWN, NOT_MET, LOOSE))],
    ('olderThan', ('3', 'weeks')): [('2001-01-01', UNKNOWN)],
    ('newerThan', ('2', 'hours')): [('2999-01-01', Other(MET, VARIES, 'X-28')),
                                    ('2001-01-01', Other(NOT_MET, VARIES, 'X-28')), ('x', UNKNOWN),
                                    (MISSING, UNKNOWN)],
    ('priorToDate', '08/05/2014'): [('2014-08-04', MET), ('2014-08-05', NOT_MET), ('2014-08-06', NOT_MET),
                                    ('x', UNKNOWN), (MISSING, UNKNOWN)],
    ('inSubnets', ('10.0.0.0/8', '192.0.2.0/24')): [
        ('10.1.0.0/16', MET), ('192.0.2.7', MET), ('10.0.0.0/7', NOT_MET), ('8.8.8.8', NOT_MET),
        ('2001:db8::/32', NOT_MET), ('x', UNKNOWN),
        ([], UNKNOWN), (MISSING, UNKNOWN)],
    ('notInSubnets', ('10.0.0.0/8',)): [('8.8.8.8', MET), ('10.0.0.0/7', MET), ('10.1.0.0/16', NOT_MET),
                                        ('x', UNKNOWN), (MISSING, UNKNOWN)],
    ('isSubnetRange', ''): [('10.0.0.0/24', MET), ('::/0', MET), ('10.0.0.1', NOT_MET), ('10.0.0.1/32', NOT_MET),
                            ('2001:db8::/32', Other(MET, NOT_MET, LOOSE)), ('2001:db8::1', Other(NOT_MET, MET, LOOSE)),
                           
                            ('x', UNKNOWN),
                            (MISSING, UNKNOWN), (7, Other(UNKNOWN, NOT_MET, LOOSE))],
    ('isPrivateSubnet', ''): [('10.0.0.0/8', MET), ('192.168.1.1', MET), ('fd00::/8', MET), ('8.8.8.0/24', NOT_MET),
                              ('0.0.0.0/0', NOT_MET),
                              ('x', UNKNOWN), (MISSING, UNKNOWN), (7, Other(UNKNOWN, MET, LOOSE))],
    ('isPublicSubnet', ''): [('8.8.8.0/24', MET), ('0.0.0.0/0', MET), ('::/0', MET), ('10.0.0.0/8', NOT_MET),
                             ('x', UNKNOWN), (MISSING, UNKNOWN)],
    ('openToEveryoneWith', HALVES[0]): [
        ([{'CIDR': half} for half in HALVES], MET), ([{'CIDRIP': half} for half in HALVES], MET),
        ([{'CIDR': HALVES[0]}], NOT_MET),
        ([], NOT_MET), (7, UNKNOWN), (MISSING, UNKNOWN)],
    ('portsInPortList', '443'): [('443', MET), (['80', '443'], MET), ('0-65535', MET), ('400-500', MET), ('443-500', MET),
                                 ('400-443', MET), ('444-500', NOT_MET),
                                 ('80', NOT_MET), (['1-100'], NOT_MET),
                                 ([], NOT_MET), (MISSING, UNKNOWN), (443, Other(MET, UNKNOWN, LOOSE))],
}
_POLICIES = {
    ('containAction', 's3:GetObject'): [
        (_actions(Action='s3:GetObject'), MET), (_actions(Action=['iam:*', 'S3:getobject']), MET),
        (_actions(Action='s3:Get*'), MET),
        (_actions(Action='*'), MET), (_actions(NotAction='iam:*'), MET), (_actions(NotAction='s3:*'), NOT_MET),
        (_actions(Action='s3:PutObject'), NOT_MET), (_actions(Action='s3:GetObj'), NOT_MET), ('x', UNKNOWN),
        (MISSING, UNKNOWN),
        (_actions(Action='s3:Get?bject'), Other(MET, NOT_MET, 'X-26')), (_actions(), Other(UNKNOWN, NOT_MET, LOOSE))],
    ('notContainAction', 's3:GetObject'): [
        (_actions(Action='s3:PutObject'), MET), (_actions(Action='s3:*'), NOT_MET), (_actions(NotAction='s3:*'), MET),
        ('x', UNKNOWN),
        (MISSING, UNKNOWN)],
    ('containAtLeastOneAction', ('iam:PassRole', 's3:GetObject')): [
        (_actions(Action='s3:*'), MET), (_actions(Action='ec2:RunInstances'), NOT_MET), ('x', UNKNOWN), (MISSING, UNKNOWN)],
    ('containEveryAction', 's3:*'): [
        (_actions(Action='s3:*'), MET), (_actions(Action=['ec2:Run*', 'S3:*']), MET), (_actions(Action='*'), MET),
        (_actions(NotAction='iam:*'), MET), (_actions(NotAction=['iam:*', 's3:DeleteBucket']), NOT_MET),
        (_actions(NotAction='s3:*'), NOT_MET), (_actions(Action='s3:GetObject'), NOT_MET),
        (_actions(Action=['s3:Get*', 's3:Put*']), NOT_MET), ('x', UNKNOWN), (MISSING, UNKNOWN), (_actions(), UNKNOWN)],
    ('containActionBesides', ('s3:*', 's3:Get*')): [
        (_actions(Action='s3:PutObject'), MET), (_actions(Action='S3:*'), MET), (_actions(Action='s3:NoSuchAction'), MET),
        (_actions(Action='s3:GetObject'), NOT_MET), (_actions(Action='iam:*'), NOT_MET),
        (_actions(NotAction='s3:Get*'), MET), (_actions(NotAction='s3:*'), NOT_MET),
        ('x', UNKNOWN), (MISSING, UNKNOWN), (_actions(), UNKNOWN)],
    ('isCrossAccount', ACCOUNT): [({'AWS': OTHER_ROOT}, MET), ({'AWS': ROOT}, NOT_MET), ({'AWS': ACCOUNT}, NOT_MET),
                                  ({'AWS': [ROOT, OTHER_ROOT]}, Other(MET, UNKNOWN, LOOSE)),
                                  ({'Service': 'ec2.amazonaws.com'}, UNKNOWN), (OTHER_ROOT, MET), (ELSEWHERE, MET),
                                  ([ROOT, OTHER_ROOT], MET), ('*', MET),
                                  (ROOT, NOT_MET),
                                  ([ACCOUNT], NOT_MET), ([], NOT_MET), (7, UNKNOWN), (MISSING, UNKNOWN)],
    ('isSameAccount', ACCOUNT): [({'AWS': ROOT}, Other(MET, UNKNOWN, LOOSE)),
                                 ({'AWS': OTHER_ROOT}, Other(NOT_MET, UNKNOWN, LOOSE)),
                                 ({'Service': 'ec2.amazonaws.com'}, UNKNOWN),
                                 (ROOT, MET), ([OTHER_ROOT, ROOT], MET), (OTHER_ROOT, NOT_MET), ([], NOT_MET),
                                 (7, UNKNOWN), (MISSING, UNKNOWN)],
    ('isAccountRoot', ACCOUNT): [({'AWS': ROOT}, MET), ({'AWS': [ACCOUNT]}, MET), ({'AWS': OTHER_ROOT}, NOT_MET),
                                 (MISSING, UNKNOWN)],
    ('allowsEveryone', ''): [
        (ALLOW, MET), ({**ALLOW, 'Condition': {'Bool': {'aws:SecureTransport': 'true'}}}, MET),
        ({**ALLOW, 'Condition': {'StringEquals': {'aws:SourceVpc': 'vpc-1'}}}, NOT_MET), ('x', UNKNOWN), (MISSING, UNKNOWN),
        ({}, Other(UNKNOWN, MET, LOOSE))],
    ('allowsEveryRequest', ''): [
        ({}, MET), ({'Condition': {'StringEquals': {'aws:PrincipalOrgID': 'o-1'}}}, MET),
        ({'Condition': {'StringEquals': {'iam:PassedToService': 'ec2.amazonaws.com'}}}, NOT_MET),
        ({'Condition': 'x'}, UNKNOWN), ('x', UNKNOWN), (MISSING, UNKNOWN)],
}
OPERATOR_CASES = [
    OperatorCase(operator, list(expected) if isinstance(expected, tuple) else expected, value,
                 *(outcome if isinstance(outcome, Other) else (outcome, outcome, '')))
    for group in (_VALUES, _NUMBERS, _TEXTS_AND_LISTS, _DATES_AND_ADDRESSES, _POLICIES)
    for (operator, expected), answers in group.items() for value, outcome in answers]
