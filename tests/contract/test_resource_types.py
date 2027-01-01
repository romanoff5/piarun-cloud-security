"""The declarations of resource pages. tools/verify_resource_pages.py shows them in a browser."""
import json
from pathlib import Path
import re

import pytest

from piarun.providers.aws.catalogue.menu import menu
from piarun.report import page, resource_types
from piarun.report.resource_types import read_declarations
from tests.pages.fields import KINDS, recorded


# The viewer knows these kinds and no others. Each one is code with tests of its own.
SECTIONS = {'fields', 'document', 'groups', 'tree', 'table', 'holders'}
FIELDS = {'text', 'code', 'choice', 'present', 'place', 'home', 'link', 'date', 'capital', 'scan', 'line', 'each', 'flat', 'list',
          'document', 'note'}
PARTS = {'name', 'named', 'text', 'code', 'entries', 'mark', 'count', 'link', 'choice', 'date', 'capital', 'place'}
COLUMNS = {'name', 'text', 'choice'}
# These have another path in the menu than in the results, so no page has content (tests/pages/reports.py).
NEVER_STORED = {'services.directconnect.connections', 'services.ecr.regions.id.images', 'services.efs.regions.id.file_systems'}
# Names that AWS gives, in parts that are empty in the synthetic account or in types without a field list.
FROM_AWS = {'AllowedRequests', 'BlockedRequests', 'CountedRequests', 'CaptchaRequests', 'ChallengeRequests', 'Issuer',
            'CustomerManagedPolicyReference', 'ManagedPolicyArn'}
DECLARED = [(provider, path, declaration) for provider, types in read_declarations().items()
            for path, declaration in types.items()]
each_type = pytest.mark.parametrize('provider, path, declaration', DECLARED, ids=[path for _, path, _ in DECLARED])


def below(field):
    """A field and those that are in it."""
    return [field, *(inner for name in field.get('fields', []) for inner in below(name))]


def fields_of(declaration):
    return [inner for section in declaration['sections'] for field in section.get('fields', []) for inner in below(field)]


def conditions(part):
    for name in ('when', 'unless'):
        yield from [part[name]] if isinstance(part.get(name), str) else part.get(name, [])


def paths_of_fields(fields, start=''):
    """The paths that these fields name. Those of an entry are behind the path of its list."""
    for field in fields:
        yield from (start + path for path in conditions(field))
        if field['kind'] in ('place', 'scan', 'home'):
            continue
        if 'path' in field:
            yield start + field['path']
        inside = f'{start}{field.get("path", "")}.*.'.replace('..', '.').lstrip('.') if field['kind'] == 'each' else start
        yield from paths_of_fields([*field.get('parts', []), *field.get('fields', [])], inside)


def paths_of(declaration):
    """The fields of the resource that a declaration names."""
    for section in declaration['sections']:
        yield from (*conditions(section), *filter(None, [section.get('count')]))
        if section['kind'] == 'fields':
            yield from paths_of_fields(section['fields'])
        elif 'path' in section:
            yield section['path']
            yield from (f'{section["path"]}.*.{column["path"]}' for column in section.get('columns', []) if 'path' in column)


def is_stored(path, known):
    """Whether the record has this field or something in it. The record writes "[]" for the entries of a list."""
    names = {name.replace('[]', '.*') for name in known}
    return any(name == path or name.startswith((path + '.', path + '[')) for name in names)


def types_of_the_menu():
    return {entry['path'] for group in menu().values() for name, service in group.items() if name != 'summaries'
            for table in service.values() if isinstance(table, dict) for entry in table.values()} | {
                entry['path'] for group in menu().values() for entry in group.get('summaries', {}).values()}


@each_type
def test_a_declaration_has_only_known_kinds_and_no_code(provider, path, declaration):
    assert {section['kind'] for section in declaration['sections']} <= SECTIONS
    assert {field['kind'] for field in fields_of(declaration)} <= FIELDS
    assert {part['kind'] for field in fields_of(declaration) for part in field.get('parts', [])} <= PARTS
    assert {column['kind'] for section in declaration['sections'] for column in section.get('columns', [])} <= COLUMNS
    assert not re.search(r'[<>{}$`]|=>|javascript', ' '.join(map(str, declaration_texts(declaration))))


def declaration_texts(node):
    if isinstance(node, dict):
        node = list(node.values())
    return [text for part in node for text in declaration_texts(part)] if isinstance(node, list) else [node]


def test_the_viewer_has_the_same_kinds():
    script = (page.SOURCE / 'js/declarations.js').read_text(encoding='utf-8')
    tables = dict(re.findall(r'const (FIELDS|SECTIONS|PARTS|COLUMNS) = \{\n(.*?)\n    \}', script, re.DOTALL))
    assert {name: set(re.findall(r'^ {8}(\w+): \{', body, re.MULTILINE)) for name, body in tables.items()} == {
        'FIELDS': FIELDS, 'SECTIONS': SECTIONS, 'PARTS': PARTS, 'COLUMNS': COLUMNS}


@each_type
def test_a_declaration_belongs_to_a_page_of_the_report(provider, path, declaration):
    linked = {part[name] for field in fields_of(declaration) for part in (field, *field.get('parts', []))
              for name in ('type', 'link') if name in part}
    holders = {section[name] for section in declaration['sections'] if section['kind'] == 'holders'
               for name in ('type', 'policies')}
    assert provider == 'aws' and {path, *linked, *holders} <= types_of_the_menu()


def test_every_page_is_declared():
    assert {path for _, path, _ in DECLARED} == types_of_the_menu()


@pytest.fixture(scope='module')
def words_of_collectors():
    """Every name that the code of the AWS provider has. A field that only some accounts have is written there."""
    folder = Path(__file__).parents[2] / 'piarun/providers/aws'
    return {word for file in folder.rglob('*.py') for word in re.findall(r'\w+', file.read_text(encoding='utf-8'))}


@each_type
def test_a_declared_field_is_one_that_a_collector_stores(provider, path, declaration, words_of_collectors):
    """A path with a mistake would say "Not in the results" for every resource."""
    fields = recorded().get(path, {})
    known = {field for kind in KINDS for field in fields.get(kind, [])}
    names = {name for field in paths_of(declaration) if not is_stored(field, known) for name in field.split('.')
             if name != '*' and not name.isdigit()}
    unknown = names - words_of_collectors - FROM_AWS
    assert sorted(name for name in unknown if name.removesuffix('_count') not in words_of_collectors) == []


def test_which_types_have_no_field_list():
    assert {path for _, path, _ in DECLARED} - set(recorded()) == NEVER_STORED | {
        f'service_groups.{group}.summaries.external_attack_surface' for group in ('compute', 'database')}


def test_all_declarations_are_in_one_file_of_the_report():
    text = resource_types.script().decode('ascii')
    head, _, content = text.partition('Piarun.resourceTypes = ')
    assert head == "'use strict'\nglobalThis.Piarun ??= {}\n" and json.loads(content) == read_declarations()


def test_a_type_is_declared_once(tmp_path):
    (tmp_path / 'aws').mkdir()
    for name in ('one', 'two'):
        (tmp_path / f'aws/{name}.json').write_text('{"services.a.b": {}}', encoding='utf-8')
    with pytest.raises(ValueError, match='two.json declares services.a.b again'):
        read_declarations(tmp_path)
