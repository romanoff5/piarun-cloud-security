"""The search for copied rule texts and inherited conditions (tools/pci_rule_texts.py)."""
import json

import pytest

from tools.pci_rule_texts import EQUAL, IN_A_ROW, RECORD, ROOT, Corpus, compare, problems, texts_of


THEIRS = ('Old widgets should be removed. The owner of a widget has to turn the key twice before the door opens.<br>'
          'Use Amazon Elastic Compute Cloud Instance Metadata Service for it.', 'Widget Keys Not Rotated For Years')
CORPUS = Corpus(THEIRS)


@pytest.mark.parametrize('text, kinds', [
    ('We say more. Old widgets should be removed.', {EQUAL}),
    ('<p>OLD widgets <b>should</b> be removed</p>', {EQUAL}),
    ('Whoever is there has to turn the key twice before leaving.', {IN_A_ROW}),
    ('Widget keys not rotated for years', {EQUAL, IN_A_ROW}),
    ('Our Widget Keys Not Rotated For Years At All', {IN_A_ROW})])
def test_a_copied_text_is_found(text, kinds):
    assert {kind for kind, _ in CORPUS.copied(text)} == kinds


@pytest.mark.parametrize('text', [
    'They ask the Amazon Elastic Compute Cloud Instance Metadata Service about it.',  # A name of six words.
    'The door opens. Remove a widget that is old.', 'Before you turn the key twice, look.', 'Widget keys', '',
    'See https://docs.aws.amazon.com/one/two/three/four/five/six/seven.html'])
def test_an_own_text_with_the_same_names_is_not_reported(text):
    assert CORPUS.copied(text) == set()


def test_titles_in_the_arguments_of_a_ruleset_are_texts():
    ruleset = {'about': 'one', 'rules': {'a.json': [{'args': ['two', 3], 'enabled': True}, {'enabled': True}]}}
    assert texts_of(ruleset) == ['one', 'two']
    assert texts_of({'description': 'a', 'rationale': 'b', 'remediation': 'c', 'references': ['d']}) == ['a', 'b', 'c']


def _rule(text, *conditions):
    return {'description': text, 'path': 'iam.users.id', 'conditions': list(conditions)}


def test_equal_conditions_are_found_whatever_the_file_is_called():
    texts, conditions, _ = compare({'theirs': _rule(THEIRS[1], 'and', ['a', 'true', ''])},
                                {'copy': _rule('Ours', 'and', ['a', 'true', '']), 'own': _rule('Ours', 'and', ['b', 'true', ''])})
    assert (texts, conditions) == ({}, {'copy': ['theirs']})


@pytest.mark.parametrize('conditions, equal', [
    (['and', ['name', 'equal', ['x']], ['iam.users.id.active', 'true', '']], True),  # Other order, path and list.
    (['and', ['active', 'true', ''], ['this.name', 'equal', 'x']], True),
    (['or', ['active', 'true', ''], ['name', 'equal', 'x']], False),
    (['and', ['active', 'false', ''], ['name', 'equal', 'x']], False),
    (['and', ['active', 'true', ''], ['name', 'equal', ['x', 'y']]], False),
    (['not', ['and', ['active', 'true', ''], ['name', 'equal', 'x']]], False)])
def test_another_form_of_the_same_question_is_equal(conditions, equal):
    theirs = _rule('', 'and', ['iam.users.id.active', 'true', ''], ['iam.users.id.name', 'equal', 'x'])
    _, found, _ = compare({'theirs': theirs}, {'copy': _rule('Ours', *conditions)})
    assert bool(found) == equal


@pytest.mark.parametrize('texts, record, message', [
    ({'a'}, {'a': 'why'}, None), ({'a'}, {}, 'too close'), (set(), {'a': 'why'}, 'not close any more'),
    ({'a'}, {'a': ''}, 'needs a reason'), ({'own'}, {'own': 'why'}, 'does not come from')])
def test_the_record_names_exactly_what_is_close(texts, record, message):
    found = problems({'texts': dict.fromkeys(texts)}, {'texts': record, 'conditions': {}}, inherited={'a'})
    assert found == [] if message is None else any(message in one for one in found)


PAGE = 'https://docs.aws.amazon.com/a/page.html'


@pytest.mark.parametrize('address, shared', [
    (PAGE, True), (PAGE + '#part', True), (PAGE.replace('page', 'other'), False), ('https://example.org/a/page.html', False)])
def test_a_shared_address_of_aws_needs_a_reason_in_own_files_too(address, shared):
    theirs = {'theirs': {'references': [PAGE, 'https://example.org/a/page.html']}}
    _, _, found = compare(theirs, {'piarun/own': {'references': [address]}})
    assert found == ({'piarun/own': {PAGE}} if shared else {})
    record = {'texts': {}, 'conditions': {}, 'addresses': {}}
    assert len(problems({'addresses': found}, record, set())) == shared
    assert not problems({'addresses': found}, record | {'addresses': dict.fromkeys(found, 'why')}, set())


def test_the_record_names_files_that_exist():
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    assert set(record) == {'texts', 'conditions', 'addresses'}
    assert all((ROOT / path).is_file() for part in record.values() for path in part)
