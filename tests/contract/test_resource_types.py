"""The declarations of resource pages. tools/verify_resource_pages.py shows them in a browser."""
import json
import re

import pytest

from piarun.providers.aws.catalogue.menu import menu
from piarun.report import page, resource_types
from piarun.report.resource_types import read_declarations
from tests.pages.fields import recorded


# The viewer knows these kinds and no others. Each one is code with tests of its own.
SECTIONS, FIELDS = {'fields', 'document', 'groups', 'tree'}, {'text', 'code', 'choice', 'present', 'place', 'link'}
DECLARED = [(provider, path, declaration) for provider, types in read_declarations().items() for path, declaration in types.items()]
each_type = pytest.mark.parametrize('provider, path, declaration', DECLARED, ids=[path for _, path, _ in DECLARED])


def fields_of(declaration):
    return [field for section in declaration['sections'] for field in section.get('fields', [])]


def types_of_the_menu():
    return {entry['path'] for group in menu().values() for name, service in group.items() if name != 'summaries'
            for table in service.values() if isinstance(table, dict) for entry in table.values()}


@each_type
def test_a_declaration_has_only_known_kinds_and_no_code(provider, path, declaration):
    assert {section['kind'] for section in declaration['sections']} <= SECTIONS
    assert {field['kind'] for field in fields_of(declaration)} <= FIELDS
    assert not re.search(r'[<>{}$`]|=>|javascript', ' '.join(map(str, declaration_texts(declaration))))


def declaration_texts(node):
    if isinstance(node, dict):
        node = list(node.values())
    return [text for part in node for text in declaration_texts(part)] if isinstance(node, list) else [node]


def test_the_viewer_has_the_same_kinds():
    script = (page.SOURCE / 'js/declarations.js').read_text(encoding='utf-8')
    tables = {name: body for name, body in re.findall(r'const (FIELDS|SECTIONS) = \{\n(.*?)\n    \}', script, re.DOTALL)}
    assert {name: set(re.findall(r'^ {8}(\w+): \{', body, re.MULTILINE)) for name, body in tables.items()} == {
        'FIELDS': FIELDS, 'SECTIONS': SECTIONS}


@each_type
def test_a_declaration_belongs_to_a_page_of_the_report(provider, path, declaration):
    linked = {field['type'] for field in fields_of(declaration) if field['kind'] == 'link'}
    assert provider == 'aws' and {path, *linked} <= types_of_the_menu()


@each_type
def test_a_declared_field_is_one_that_a_collector_stores(provider, path, declaration):
    """A path with a mistake would say "Not in the results" for every resource."""
    known = {field for fields in recorded()[path].values() for field in fields}
    for field in [section for section in declaration['sections'] if 'path' in section] + [
            field for section in declaration['sections'] if section['kind'] == 'fields' for field in section['fields']]:
        assert field['kind'] == 'place' or any(name == field['path'] or name.startswith(field['path'] + '.') for name in known), field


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
