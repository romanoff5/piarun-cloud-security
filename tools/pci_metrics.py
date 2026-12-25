"""PCI: count rules, imports, tests and replacement sizes of an audited commit, for the documents in docs/pci.

Reads Git objects and the inventory that tools/pci_provenance.py wrote. Paths that AGENTS.md excludes are not read.
It imports no scanner code and needs no network.

    python tools/pci_metrics.py --audited COMMIT --inventory CSV --provenance JSON --output JSON
"""
import argparse
import ast
import collections
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.pci_exclusions import unread  # noqa: E402
from tools.pci_provenance import git, read_blobs, tree  # noqa: E402

INHERITED = {'P1', 'P2', 'P3'}
PROVIDERS = ('aws', 'azure', 'gcp', 'kubernetes', 'aliyun', 'oci', 'do')


def is_production(path):
    return path.startswith('ScoutSuite/') or path == 'scout.py'


def total(rows):
    rows = list(rows)
    return {'files': len(rows), 'lines': sum(row['loc'] for row in rows),
            'upstream_lines': sum(row['upstream_lines'] for row in rows)}


def grouped(rows, key):
    groups = collections.defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return {name: total(members) for name, members in sorted(groups.items())}


def rules(rows, text):
    """Rule files by provider and category, and what the default ruleset enables."""
    result = {}
    category = {row['path']: row['category'] for row in rows}

    def by_category(base, names):
        return dict(sorted(collections.Counter(category[base + 'findings/' + name] for name in names).items()))

    for provider in PROVIDERS:
        base = f'ScoutSuite/providers/{provider}/rules/'
        files = {path.rsplit('/', 1)[1]: json.loads(text(path))
                 for path in category if path.startswith(base + 'findings/')}
        listed = json.loads(text(base + 'rulesets/default.json'))['rules']
        enabled = {name: sum(1 for entry in entries if entry.get('enabled')) for name, entries in listed.items()}
        enabled = {name: count for name, count in enabled.items() if count}
        result[provider] = {
            'rule_files': len(files),
            'rule_files_by_category': by_category(base, files),
            'rule_files_listed_in_default_ruleset': len(listed),
            'default_rule_files': len(enabled), 'default_rule_instances': sum(enabled.values()),
            'default_by_category': by_category(base, enabled),
            'default_with_evidence_policy': sum(1 for name in enabled if files[name].get('evidence_policy')),
            'without_remediation': sum(1 for rule in files.values() if not rule.get('remediation')),
        }
    return result


def imports(rows, text):
    """Internal imports of production modules. A module counts as local (P4) or inherited (P1-P3) by its file."""
    info = {row['path']: row for row in rows}
    modules = {path[:-3].replace('/', '.').removesuffix('.__init__'): path
               for path in info if path.startswith('ScoutSuite/') and path.endswith('.py') and not unread(path)}
    top, lazy, uses = set(), set(), collections.defaultdict(set)
    for module, path in modules.items():
        syntax = ast.parse(text(path).lstrip('\ufeff'))
        outer = set()
        for node in ast.walk(syntax):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                outer.update(id(child) for child in ast.walk(node))
        for node in ast.walk(syntax):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names = [f'{node.module}.{alias.name}' if f'{node.module}.{alias.name}' in modules else node.module
                         for alias in node.names]
            else:
                continue
            for name in set(names) & set(modules):
                if modules[name] != path:
                    (lazy if id(node) in outer else top).add((module, name))
                    uses[path].add(modules[name])
    local = [path for path in modules.values() if info[path]['category'] == 'P4' and info[path]['loc']]
    inherited = {path for path in modules.values() if info[path]['category'] in INHERITED and info[path]['loc']}
    bound = [path for path in local if uses[path] & inherited]
    needed = collections.Counter(used for path in local for used in uses[path] & inherited)
    everyone = collections.Counter(used for path in uses for used in uses[path])
    free = sorted(set(local) - set(bound))
    return {'modules': len(modules), 'top_level_pairs': len(top), 'pairs_only_in_functions': len(lazy - top),
            'local_modules_with_code': total(info[path] for path in local),
            'local_modules_that_import_inherited': total(info[path] for path in bound),
            'local_modules_without_inherited_imports': total(info[path] for path in free),
            'local_modules_without_inherited_imports_list': free,
            'inherited_modules_most_used_by_local': needed.most_common(6),
            'modules_most_used': everyone.most_common(6)}


def tests(rows, text):
    paths = [row['path'] for row in rows if re.fullmatch(r'tests/[^/]+\.py', row['path'])]
    paths = [path for path in paths if not unread(path)]
    source = {path: text(path) for path in paths}

    def matching(pattern):
        return sum(1 for body in source.values() if re.search(pattern, body))

    return {
        'python_files_in_tests': len(paths), 'test_modules': sum(1 for path in paths if path.startswith('tests/test_')),
        'files_that_import_scanner_modules': matching(r'(from|import) ScoutSuite'),
        'files_that_patch_objects': matching(r"patch\(['\"]ScoutSuite|patch\.object"),
        'files_that_name_a_provider_package': {provider: matching(rf'providers[./]{provider}\b') for provider in PROVIDERS},
    }


def aws_services(rows):
    """Upstream lines for each AWS service, to size tickets. Facade, resource and rule files only."""
    fields = ('code_lines', 'code_upstream', 'rules', 'rules_inherited', 'rule_upstream')
    result = collections.defaultdict(lambda: dict.fromkeys(fields, 0))
    for row in rows:
        parts = row['path'].split('/')
        if row['component'] != 'provider aws':
            continue
        if row['layer'] in ('provider facade', 'resource model') and len(parts) > 4:
            cell = result[parts[4].removesuffix('.py').removesuffix('_public')]
            cell['code_lines'] += row['loc']
            cell['code_upstream'] += row['upstream_lines']
        elif row['layer'] == 'rule':
            cell = result[parts[5].split('-')[0]]
            cell['rules'] += 1
            cell['rules_inherited'] += row['category'] in INHERITED
            cell['rule_upstream'] += row['upstream_lines']
    return dict(sorted(result.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    for name in ('--audited', '--inventory', '--provenance', '--output'):
        parser.add_argument(name, required=True)
    options = parser.parse_args()
    audited = git('rev-parse', options.audited + '^{commit}').decode().strip()
    files = tree(audited)
    with open(options.inventory, encoding='utf-8', newline='') as stream:
        rows = [{**row, 'loc': int(row['loc']), 'upstream_lines': int(row['upstream_lines'])}
                for row in csv.DictReader(stream)]
    if {row['path'] for row in rows} != set(files):
        raise SystemExit('The inventory does not describe this commit')
    wanted = [path for path in files if path.endswith(('.py', '.json')) and not unread(path)]
    blobs = read_blobs([files[path] for path in wanted])

    def text(path):
        if unread(path):
            raise PermissionError(path)
        return blobs[files[path]].decode('utf-8')

    summary = json.loads(Path(options.provenance).read_text(encoding='utf-8'))
    if summary['audited'] != audited:
        raise SystemExit('The provenance summary describes another commit')
    summary.pop('functions', None)
    production = [row for row in rows if is_production(row['path'])]
    counted = [row for row in production if row['category'] not in ('P5', 'P6')]
    open_work = [row for row in rows if row['disposition'] != 'RETAIN']
    result = {
        'provenance': summary,
        'denominators': {
            'all_tracked_files': total(rows), 'production': total(production),
            'production_without_third_party_and_generated': total(counted),
            'to_replace_or_resolve': total(open_work),
            'to_replace_or_resolve_production': total(row for row in open_work if is_production(row['path'])),
            'to_replace_or_resolve_tests_docs_tools': total(row for row in open_work if not is_production(row['path'])),
            'upstream_lines_inside_retained_production_files': total(
                row for row in counted if row['disposition'] == 'RETAIN')['upstream_lines'],
        },
        'by_component': grouped((row for row in rows if row['category'] != 'P5'), lambda row: row['notes'][:3]),
        'by_component_and_disposition': grouped(rows, lambda row: row['notes'][:3] + ' ' + row['disposition']),
        'by_phase_and_disposition': grouped(rows, lambda row: row['phase'] + ' ' + row['disposition']),
        'production_by_provider': grouped(counted, lambda row: row['component']),
        'rules': rules(rows, text), 'imports': imports(rows, text), 'tests': tests(rows, text),
        'aws_services': aws_services(rows),
    }
    Path(options.output).write_text(json.dumps(result, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
