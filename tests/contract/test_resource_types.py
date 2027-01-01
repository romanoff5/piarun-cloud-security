"""The declarations of resource pages. tools/verify_resource_pages.py shows them in a browser."""
import json
import re

import pytest

from piarun.providers.aws.catalogue.menu import menu
from piarun.report import page, resource_types
from piarun.report.resource_types import read_declarations
from tests.pages.fields import recorded


# The viewer knows these kinds and no others. Each one is code with tests of its own.
SECTIONS = {'fields', 'document', 'groups', 'tree', 'table', 'holders'}
FIELDS = {'text', 'code', 'choice', 'present', 'place', 'link', 'date', 'capital', 'scan', 'line', 'each', 'list', 'note'}
PARTS, COLUMNS = {'name', 'text', 'code', 'entries'}, {'name', 'text', 'choice'}
# Collectors store these only in some accounts: policies of IAM for a bucket (steps/buckets.py), edges to other accounts
# (iam/attack_paths_p5d.py), recovery points (facade/operational_evidence.py), tables without details (facade/dynamodb.py).
SOMETIMES = {
    'services.s3.buckets': {
        'groups', 'roles', 'users', 'iam_policies_unread', 'p5d_attack_path_details', 'p5d_attack_path_details_truncated',
        'm10q_backup.operational_rpo.state', 'm10q_backup.operational_rpo.latest_available_point_at',
        'm10q_backup.operational_rpo.age_minutes'},
    'services.dynamodb.regions.id.tables': {'details_collection_status'},
}
# Inside of lists that are empty in the synthetic account. tools/storage_page_checks.py fills them.
EMPTY_LISTS = {'services.s3.buckets': [f'm10q_backup.restore_test_jobs_observed.*.{name}' for name in (
    'restore_job_id', 'status', 'validation_status')]}
# The types of step 4, from the field lists: storage and databases without a template of our own.
STORAGE = {f'services.{name}' for name in (
    's3.buckets', 'dynamodb.regions.id.tables', 'elasticache.regions.id.vpcs.id.clusters',
    'elasticache.regions.id.vpcs.id.subnet_groups', 'elasticache.regions.id.parameter_groups',
    'elasticache.regions.id.security_groups', 'rds.regions.id.vpcs.id.instances',
    'rds.regions.id.vpcs.id.snapshots', 'rds.regions.id.vpcs.id.subnet_groups', 'rds.regions.id.parameter_groups',
    'rds.regions.id.security_groups', 'redshift.regions.id.vpcs.id.clusters', 'redshift.regions.id.parameter_groups',
    'redshift.regions.id.security_groups')}
DECLARED = [(provider, path, declaration) for provider, types in read_declarations().items()
            for path, declaration in types.items()]
each_type = pytest.mark.parametrize('provider, path, declaration', DECLARED, ids=[path for _, path, _ in DECLARED])


def below(field):
    """A field and those that are in it."""
    return [field, *(inner for name in field.get('fields', []) for inner in below(name))]


def fields_of(declaration):
    return [inner for section in declaration['sections'] for field in section.get('fields', []) for inner in below(field)]


def paths_of_fields(fields, start=''):
    """The paths that these fields name. Those of an entry are behind the path of its list."""
    for field in fields:
        if field['kind'] in ('place', 'scan'):
            continue
        yield from (start + field[name] for name in ('when', 'unless', 'path') if name in field)
        inside = f'{start}{field["path"]}.*.' if field['kind'] == 'each' else start
        yield from paths_of_fields([*field.get('parts', []), *field.get('fields', [])], inside)


def paths_of(declaration):
    """The fields of the resource that a declaration names."""
    for section in declaration['sections']:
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
            for table in service.values() if isinstance(table, dict) for entry in table.values()}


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
    linked = {field['type'] for field in fields_of(declaration) if field['kind'] == 'link'}
    holders = {section[name] for section in declaration['sections'] if section['kind'] == 'holders'
               for name in ('type', 'policies')}
    assert provider == 'aws' and {path, *linked, *holders} <= types_of_the_menu()


def test_every_page_of_storage_and_databases_is_declared():
    assert STORAGE <= {path for _, path, _ in DECLARED}


@each_type
def test_a_declared_field_is_one_that_a_collector_stores(provider, path, declaration):
    """A path with a mistake would say "Not in the results" for every resource."""
    known = {field for fields in recorded()[path].values() for field in fields}
    sometimes = SOMETIMES.get(path, set())
    assert [name for name in paths_of(declaration) if not is_stored(name, known) and not any(
        name == field or name.startswith(f'{field}.') for field in sometimes)] == EMPTY_LISTS.get(path, [])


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
