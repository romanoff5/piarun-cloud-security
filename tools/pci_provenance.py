"""PCI-01: measure where each tracked file of an audited commit comes from, using Git objects only.

Reads the local repository and writes a CSV and a JSON summary. It imports no scanner code, starts no
process except git, and needs no network. A full clone is required, because the upstream baseline is an
ancestor of the audited commit.

    python tools/pci_provenance.py --audited COMMIT --csv FILE --json FILE [--authors]

The numbers describe correspondence of text and structure. They are not proof of authorship or ownership.
"""
import argparse
import ast
import collections
import csv
import difflib
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = '7909f2fc6186063e5c9e7ddef8c4d7d1072c8f3d'  # nccgroup/ScoutSuite master, version 5.14.0.
WORKERS = 6
BINARY = ('.zip', '.ico', '.webp', '.png')
# AGENTS.md excludes these from reading. They are compared by blob ID only and count no lines.
UNREAD = ('.env*', '*.pem', '*.key', 'id_rsa*', 'secrets.*', '*.pcap*', '*.har', '*.log', '*.sqlite*', '*.db')
UNREAD_FOLDERS = {'wordlists', 'node_modules', '.git', 'dist', 'build'}
# The only exception of AGENTS.md: source code whose name looks like a secret. Each file is named by its full path after a
# person has checked that it is code. A pattern here would defeat the exclusion.
READABLE_SOURCE = frozenset({'ScoutSuite/providers/aws/resources/secretsmanager/secrets.py'})

# Content that somebody else publishes. Everything else is measured.
THIRD_PARTY = {
    'LICENSE': 'License text of the Free Software Foundation',
    'ScoutSuite/output/data/includes.zip':
        'Bootstrap, Bootswatch, Handlebars, jQuery, Font Awesome; see tools/report_assets.json',
    'ScoutSuite/data/aws/ip-ranges/aws.json': 'IP ranges published by Amazon Web Services',
}
# Output of a tool, or recorded results of a run, that nobody edits by hand.
GENERATED = {
    'constraints/*.lock': 'Resolved package hashes',
    'constraints/*.txt': 'Resolved package versions',
    'docs/aws-policy/*.json': 'Written by tools/aws_minimal_policy.py',
    'docs/modernization/evidence/*.json': 'Recorded results of validation runs',
    'docs/design/screenshots/*': 'Written by tools/capture_report_screens.py',
    'tests/data/m07-provider-preservation.json': 'Recorded hashes of provider files',
    'tests/data/provider-catalogs.json': 'Recorded catalog of providers and rules',
    'tests/data/p5_finding_goldens.json': 'Recorded findings of tools/p5_finding_goldens.py',
}
LAYERS = (
    ('ScoutSuite/providers/*/facade/*', 'provider facade'), ('ScoutSuite/providers/*/resources/*', 'resource model'),
    ('ScoutSuite/providers/*/rules/findings/*', 'rule'), ('ScoutSuite/providers/*/rules/rulesets/*', 'ruleset'),
    ('ScoutSuite/providers/*/rules/catalogs/*', 'catalog'), ('ScoutSuite/providers/*/rules/*', 'rule condition or filter'),
    ('ScoutSuite/providers/*/authentication_strategy*.py', 'authentication'),
    ('ScoutSuite/providers/*', 'provider core'),
    ('ScoutSuite/core/cli_parser.py', 'command line'), ('ScoutSuite/__main__.py', 'orchestration'),
    ('ScoutSuite/core/run_context.py', 'orchestration'), ('ScoutSuite/core/server.py', 'report server'),
    ('ScoutSuite/core/*', 'rule engine and evidence'), ('ScoutSuite/report_tools.py', 'command line'),
    ('ScoutSuite/output/data/html/*', 'report template'),
    ('ScoutSuite/output/data/inc-scoutsuite/*', 'report script or style'),
    ('ScoutSuite/output/data/*', 'report asset'), ('ScoutSuite/output/*', 'report encoder'),
    ('ScoutSuite/*', 'shared utility'), ('scout.py', 'command line'), ('tests/data/*', 'test fixture'),
    ('tests/*', 'test'), ('conftest.py', 'test'), ('tools/*', 'tool'), ('scripts/*', 'install script'),
    ('.github/*', 'ci'), ('docker/*', 'container'), ('docs/*', 'documentation'), ('.scratch/*', 'documentation'),
    ('*.md', 'documentation'), ('*', 'packaging or configuration'),
)
TEST_LAYERS = {'test', 'test fixture'}
# Judgement, not measurement: component of docs/pci/PCI-01/PCI-01-COMPONENT-ASSESSMENT.md and what to do with it until
# its replacement phase. The end state follows from the category, see end_state().
COMPONENTS = (
    ('ScoutSuite/output/data/includes.zip', 'C17', 'RETAIN'), ('ScoutSuite/output/data/*', 'C15', 'REFACTOR'),
    ('ScoutSuite/output/*', 'C14', 'REFACTOR'), ('ScoutSuite/core/server.py', 'C16', 'RETAIN'),
    ('ScoutSuite/__main__.py', 'C02', 'REFACTOR'), ('ScoutSuite/core/run_context.py', 'C02', 'RETAIN'),
    ('ScoutSuite/core/cli_parser.py', 'C01', 'RETAIN'), ('ScoutSuite/report_tools.py', 'C01', 'RETAIN'),
    ('scout.py', 'C01', 'RETAIN'),
    ('ScoutSuite/core/rule_evidence.py', 'C10', 'REFACTOR'), ('ScoutSuite/core/finding*.py', 'C10', 'RETAIN'),
    ('ScoutSuite/core/evidence_snapshot.py', 'C10', 'RETAIN'), ('ScoutSuite/core/semantic_replay.py', 'C10', 'RETAIN'),
    ('ScoutSuite/core/*', 'C09', 'REFACTOR'),
    ('ScoutSuite/providers/*/authentication_strategy*.py', 'C04', 'RETAIN'),
    ('ScoutSuite/providers/base/*', 'C03', 'REFACTOR'), ('ScoutSuite/providers/*/rules/*', None, None),
    ('ScoutSuite/providers/aws/provider.py', 'C06', 'REFACTOR'),
    ('ScoutSuite/providers/aws/coverage_matrix.py', 'C13', 'RETAIN'),
    ('ScoutSuite/providers/aws/resources/coverage_reconciliation*.py', 'C13', 'RETAIN'),
    ('ScoutSuite/providers/aws/resources/iam/attack_paths*.py', 'C13', 'RETAIN'),
    ('ScoutSuite/providers/aws/resources/iam/relationship_graph*.py', 'C13', 'RETAIN'),
    ('ScoutSuite/providers/aws/*', 'C05', 'RETAIN'),
    ('ScoutSuite/providers/azure/*', 'C07', 'DEFER'), ('ScoutSuite/providers/gcp/*', 'C07', 'DEFER'),
    ('ScoutSuite/providers/*/*', 'C08', 'INVESTIGATE'), ('ScoutSuite/*', 'C03', 'REFACTOR'),
    ('docker/*', 'C19', 'INVESTIGATE'), ('tests/*', 'C18', 'RETAIN'), ('conftest.py', 'C18', 'RETAIN'),
    ('pytest.ini', 'C18', 'RETAIN'), ('.coveragerc', 'C18', 'RETAIN'), ('.github/*', 'C18', 'RETAIN'),
    ('tools/*', 'C18', 'RETAIN'), ('docs/*', 'C20', 'RETAIN'), ('.scratch/*', 'C20', 'RETAIN'), ('*.md', 'C20', 'RETAIN'),
    ('*', 'C19', 'RETAIN'),
)
RULES = {'aws': ('C11', 'RETAIN'), 'azure': ('C12', 'DEFER'), 'gcp': ('C12', 'DEFER')}
PROVIDER_PHASES = {'azure': 'PCI-09A', 'gcp': 'PCI-09B', 'kubernetes': 'PCI-10A', 'aliyun': 'PCI-10B', 'oci': 'PCI-10C',
                   'do': 'PCI-10D'}
# Phase of docs/pci/PCI-01/PCI-01-ROADMAP.md that replaces or reviews a component;
# for tests, the phase that writes the contract tests.
PHASES = {'C01': 'PCI-08', 'C02': 'PCI-08', 'C03': 'PCI-05', 'C04': 'PCI-05', 'C05': 'PCI-05', 'C06': 'PCI-05',
          'C09': 'PCI-04', 'C10': 'PCI-04', 'C11': 'PCI-06',
          'C14': 'PCI-07', 'C15': 'PCI-07', 'C16': 'PCI-07', 'C17': 'PCI-07', 'C18': 'PCI-02', 'C19': 'PCI-08',
          'C13': 'PCI-05', 'C20': 'PCI-11'}
LICENCES = {
    'LICENSE': 'Verbatim text of GPL-2.0', 'ScoutSuite/output/data/includes.zip': 'MIT; CC-BY-4.0 AND OFL-1.1 AND MIT',
    'ScoutSuite/data/aws/ip-ranges/aws.json': 'None stated by the publisher',
}


def git(*arguments, **options):
    return subprocess.run(['git', '-C', str(ROOT), *arguments], check=True, capture_output=True, **options).stdout


def comparable_history(upstream, audited, folder):
    """Two commits, upstream then audited, without the excluded paths. Returns them and the environment to read them.

    Copy detection of git blame reads any file of a commit. Files that are not in the commit cannot be read. The
    trees hold blob IDs only, and all new objects go to a temporary folder, never to the repository.
    """
    store = Path(git('rev-parse', '--path-format=absolute', '--git-path', 'objects').decode().strip())
    objects = Path(folder) / 'objects'
    objects.mkdir()
    environment = {**os.environ, 'GIT_OBJECT_DIRECTORY': str(objects), 'GIT_ALTERNATE_OBJECT_DIRECTORIES': str(store),
                   'GIT_INDEX_FILE': str(Path(folder) / 'index')}
    for role in ('AUTHOR', 'COMMITTER'):
        environment.update({f'GIT_{role}_NAME': 'audit', f'GIT_{role}_EMAIL': 'audit@invalid', f'GIT_{role}_DATE': '@0 +0000'})
    parent, commits = [], []
    for commit in (upstream, audited):
        git('read-tree', commit, env=environment)
        excluded = [path for path in tree(commit) if unread(path)]
        if excluded:
            git('update-index', '--force-remove', '--', *excluded, env=environment)
        content = git('write-tree', env=environment).decode().strip()
        commits.append(git('commit-tree', *parent, '-m', 'audit', content, env=environment).decode().strip())
        parent = ['-p', commits[-1]]
    return commits, environment


def tree(commit):
    """Path to blob ID. A symlink's content is its target, as on a checkout without symlink support."""
    rows = git('ls-tree', '-r', '-z', commit).decode('utf-8').split('\0')
    return {row.split('\t', 1)[1]: row.split()[2] for row in rows if row}


def read_blobs(blobs):
    """Read many blobs through one git process."""
    names = sorted(set(blobs))
    raw = subprocess.run(['git', '-C', str(ROOT), 'cat-file', '--batch'], input='\n'.join(names).encode() + b'\n',
                         check=True, capture_output=True).stdout
    result, position = {}, 0
    for name in names:
        end = raw.index(b'\n', position)
        size = int(raw[position:end].split()[2])
        result[name] = raw[end + 1:end + 1 + size]
        position = end + 1 + size + 1
    return result


def unread(path):
    if path in READABLE_SOURCE:
        return False
    *folders, name = path.split('/')
    return bool(UNREAD_FOLDERS & set(folders)) or any(fnmatch.fnmatchcase(name.lower(), pattern) for pattern in UNREAD)


def assessed_as(path):
    """Component ID and disposition from the component assessment."""
    component, disposition = next((one, two) for pattern, one, two in COMPONENTS if fnmatch.fnmatchcase(path, pattern))
    return (component, disposition) if component else RULES.get(path.split('/')[2], ('C12', 'INVESTIGATE'))


def end_state(row):
    """The owner's objective is an independent implementation, so all upstream-derived content is replaced."""
    if row['path'] == 'LICENSE' or row['category'] in ('P5', 'P6'):
        return 'RETAIN'
    return {'P4': 'RETAIN', 'P7': 'INVESTIGATE'}.get(row['category'], 'REPLACE')


def phase_of(path, component):
    parts = path.split('/')
    provider = parts[2] if path.startswith('ScoutSuite/providers/') else \
        parts[5] if path.startswith('ScoutSuite/output/data/html/partials/') and len(parts) > 6 else ''
    return PROVIDER_PHASES.get(provider) or PHASES[component]


def licence_of(row):
    if row['path'] in LICENCES:
        return LICENCES[row['path']]
    if row['path'].startswith('docker/') and row['upstream_lines']:
        return 'GPL-2.0-only; earlier BSD-3-Clause, see licence assessment L-02'
    return 'GPL-2.0-only'


def source_lines(raw):
    """Lines that are not blank, without surrounding or repeated white space."""
    return [' '.join(line.split()) for line in raw.decode('utf-8', 'replace').splitlines() if line.strip()]


def normal_form(path, raw):
    """A digest that ignores formatting, or None when the file type has no such form."""
    try:
        if path.endswith('.json'):
            value = json.dumps(json.loads(raw.decode('utf-8-sig')), sort_keys=True)
        elif path.endswith('.py'):
            value = ast.dump(ast.parse(raw.decode('utf-8-sig')))
        else:
            value = '\n'.join(source_lines(raw))
    except (ValueError, SyntaxError):
        value = '\n'.join(source_lines(raw))
    return hashlib.sha256(value.encode('utf-8', 'surrogatepass')).hexdigest()


def python_units(raw):
    """Name to (digest, lines, normalized source) of every function and method, without docstrings."""
    units = {}

    def strip(node):
        body = getattr(node, 'body', None)
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant):
            node.body = body[1:] or [ast.Pass()]
        return node

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + child.name
                digest = hashlib.sha256(ast.dump(strip(child)).encode()).hexdigest()
                units[name] = (digest, child.end_lineno - child.lineno + 1, ast.unparse(child).splitlines())
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + '.')

    try:
        visit(ast.parse(raw.decode('utf-8-sig')), '')
    except SyntaxError:
        pass
    return units


BLAME_HEADER = re.compile(rb'^(\^?)([0-9a-f]{40}) \d+ \d+')


def blame(upstream, audited, path, environment):
    """(lines of the audited file that are already in the upstream tree, all lines), blank lines left out.

    ``-w -M -C -C`` follows moved lines, and lines copied from any upstream file when this file is new.
    """
    raw = git('blame', '--porcelain', '-w', '-M', '-C', '-C', upstream + '..' + audited, '--', path, env=environment)
    boundary, commit, old, total = set(), None, 0, 0
    for line in raw.split(b'\n'):
        header = BLAME_HEADER.match(line)
        if header:
            commit = header.group(2)
        elif line == b'boundary':
            boundary.add(commit)
        elif line.startswith(b'\t') and line.strip():
            total += 1
            old += commit in boundary
    return old, total


def layer_of(path):
    return next(layer for pattern, layer in LAYERS if fnmatch.fnmatchcase(path, pattern))


def component_of(path):
    parts = path.split('/')
    if path.startswith('ScoutSuite/providers/') and len(parts) > 3:
        return 'provider ' + parts[2]
    if path.startswith('ScoutSuite/output/data/html/partials/') and len(parts) > 6:
        return 'report ' + parts[5]
    if path.startswith('ScoutSuite/output'):
        return 'report shared'
    return 'core' if path.startswith('ScoutSuite/') or path == 'scout.py' else parts[0] if len(parts) > 1 else 'root'


def listed(path, table):
    return next((note for pattern, note in table.items() if fnmatch.fnmatchcase(path, pattern)), None)


def nearest(path, lines, candidates):
    """The upstream file of the same type that contains the largest share of these lines, for new files."""
    own = collections.Counter(line for line in lines if len(line) > 12)
    size = sum(own.values())
    if not size:
        return 0.0, ''
    best = (0.0, '')
    for other, counter in candidates.items():
        shared = sum(min(count, counter[line]) for line, count in own.items() if line in counter)
        if shared / size > best[0]:
            best = (shared / size, other)
    return best


def rule_content(raw):
    """The parts of a rule that its author chooses. The keys, paths and display fields follow from the format."""
    try:
        rule = json.loads(raw.decode('utf-8-sig'))
        texts = {' '.join(str(rule[key]).split()) for key in ('description', 'rationale', 'remediation') if rule.get(key)}
        return texts | ({json.dumps(rule['conditions'], sort_keys=True)} if rule.get('conditions') else set())
    except (ValueError, KeyError, TypeError, AttributeError):
        return set()


def classify(row):
    """Apply the documented thresholds. Returns category and confidence."""
    if row['third_party']:
        return 'P5', 'high'
    if row['generated']:
        return 'P6', 'high'
    if row['correspondence'] in ('identical', 'moved', 'formatting only'):
        return 'P1', 'high'
    if unread(row['path']):
        return 'P7', 'unknown'
    if row['correspondence'] == 'same path':
        retained, surviving = row['upstream_retained'], row['upstream_share']
        category = 'P2' if retained >= 0.5 else 'P3' if surviving > 0 or retained > 0 else 'P4'
        return category, 'medium' if 0.35 <= retained < 0.65 else 'high'
    if row['binary']:
        return 'P4', 'medium'
    if row['own_rule_content']:
        return 'P4', 'medium' if row['upstream_share'] >= 0.05 or row['nearest_share'] >= 0.35 else 'high'
    # A new path. Copied lines are lineage; similar lines alone can follow from the same format.
    if row['upstream_share'] >= 0.5:
        return 'P2', 'medium'
    if row['upstream_share'] >= 0.2:
        return 'P7', 'low'
    if row['nearest_share'] >= 0.6:
        return 'P7', 'low'
    return 'P4', 'high' if row['nearest_share'] < 0.35 and row['upstream_share'] < 0.05 else 'medium'


def measure(upstream, audited):
    before, after = tree(upstream), tree(audited)
    content = read_blobs([blob for files in (before, after) for path, blob in files.items() if not unread(path)])
    by_blob, by_form = {}, {}
    for path, blob in before.items():
        by_blob.setdefault(blob, path)
        if unread(path):
            continue
        by_form.setdefault((Path(path).suffix, normal_form(path, content[blob])), path)
    need_blame = [path for path, blob in after.items()
                  if before.get(path) != blob and blob not in by_blob and not path.endswith(BINARY)
                  and not unread(path)]
    with tempfile.TemporaryDirectory(prefix='pci-audit-') as folder, ThreadPoolExecutor(WORKERS) as pool:
        (first, second), environment = comparable_history(upstream, audited, folder)
        blamed = dict(zip(need_blame, pool.map(lambda path: blame(first, second, path, environment), need_blame)))
    pools = collections.defaultdict(dict)
    for path, blob in before.items():
        if not path.endswith(BINARY) and not unread(path) and len(content[blob]) < 500000:
            pools[Path(path).suffix][path] = collections.Counter(source_lines(content[blob]))
    rule_files = 'ScoutSuite/providers/*/rules/findings/*.json'
    known_rules = set().union(*(rule_content(content[blob]) for path, blob in before.items()
                                if fnmatch.fnmatchcase(path, rule_files)))
    rows = []
    for path, blob in sorted(after.items()):
        binary = path.endswith(BINARY) or unread(path)  # Neither has countable lines.
        lines = [] if binary else source_lines(content[blob])
        row = {'path': path, 'layer': layer_of(path), 'component': component_of(path), 'loc': len(lines), 'binary': binary,
               'third_party': listed(path, THIRD_PARTY), 'generated': listed(path, GENERATED),
               'upstream_path': '', 'upstream_share': 0.0, 'upstream_retained': 0.0, 'upstream_lines': 0,
               'nearest_share': 0.0, 'nearest_path': '', 'upstream_lines_by_diff': 0, 'own_rule_content': False}
        form = (Path(path).suffix, None if binary else normal_form(path, content[blob]))
        if before.get(path) == blob:
            row.update(correspondence='identical', upstream_path=path)
        elif blob in by_blob and content.get(blob, b'').strip():
            row.update(correspondence='moved', upstream_path=by_blob[blob])
        elif path in before and not binary and normal_form(path, content[before[path]]) == form[1]:
            row.update(correspondence='formatting only', upstream_path=path)
        elif path not in before and not binary and len(lines) > 3 and form in by_form:
            row.update(correspondence='moved', upstream_path=by_form[form])
        elif path in before:
            row.update(correspondence='same path', upstream_path=path)
        else:
            row['correspondence'] = 'none'
        if row['correspondence'] in ('identical', 'moved', 'formatting only'):
            row.update(upstream_share=1.0, upstream_retained=1.0, upstream_lines=len(lines),
                       upstream_lines_by_diff=len(lines))
        elif not binary:
            old, total = blamed.get(path, (0, len(lines)))
            row.update(upstream_lines=old, upstream_share=old / total if total else 0.0)
            if path in before:
                origin = source_lines(content[before[path]])
                blocks = difflib.SequenceMatcher(None, origin, lines, False).get_matching_blocks()
                kept = sum(block.size for block in blocks)
                row['upstream_retained'] = kept / len(origin) if origin else 0.0
                row['upstream_lines_by_diff'] = kept
            else:
                row['nearest_share'], row['nearest_path'] = nearest(path, lines, pools[Path(path).suffix])
                chosen = rule_content(content[blob]) if fnmatch.fnmatchcase(path, rule_files) else set()
                row['own_rule_content'] = bool(chosen) and not chosen & known_rules
        row['category'], row['confidence'] = classify(row)
        rows.append(row)
    return rows, units(before, after, content), before


def units(before, after, content):
    """Compare Python functions and methods by their syntax tree, across all files."""
    known, names = collections.defaultdict(set), {}
    for path, blob in before.items():
        if path.endswith('.py') and not unread(path):
            names[path] = python_units(content[blob])
            for digest, _, _ in names[path].values():
                known[digest].add(path)
    result = []
    for path, blob in sorted(after.items()):
        if not path.endswith('.py') or unread(path):
            continue
        for name, (digest, size, text) in python_units(content[blob]).items():
            previous = names.get(path, {}).get(name)
            if previous and previous[0] == digest:
                state = 'unchanged'
            elif digest in known and size > 3:
                state = 'moved'
            elif previous:
                # The share of the upstream function that is still there.
                kept = sum(block.size for block in
                           difflib.SequenceMatcher(None, previous[2], text, False).get_matching_blocks())
                state = 'modified' if kept / len(previous[2]) >= 0.5 else 'rewritten'
            else:
                state = 'new'
            result.append({'path': path, 'name': name, 'lines': size, 'state': state})
    return result


def summarize(rows, functions, before, upstream, audited):
    def table(selected, key):
        result = {}
        for row in selected:
            cell = result.setdefault(row[key], {}).setdefault(row['category'], {'files': 0, 'loc': 0, 'upstream_lines': 0})
            cell['files'] += 1
            cell['loc'] += row['loc']
            cell['upstream_lines'] += row['upstream_lines']
        return result

    for row in rows:
        row['scope'] = ('tests' if row['layer'] in TEST_LAYERS else
                        'production' if row['path'].startswith('ScoutSuite/') or row['path'] == 'scout.py' else 'other')
        row['kind'] = 'python' if row['path'].endswith('.py') else 'data or other'
    counted = [row for row in rows if row['category'] not in ('P5', 'P6')]
    states = {}
    for item in functions:
        top = item['path'].split('/')[0]
        scope = {'ScoutSuite': 'production', 'tests': 'tests'}.get(top, 'other')
        cell = states.setdefault(scope, {}).setdefault(item['state'], {'functions': 0, 'lines': 0})
        cell['functions'] += 1
        cell['lines'] += item['lines']
    present = {row['path'] for row in rows}
    return {
        'upstream': upstream, 'audited': audited, 'audited_tree': git('rev-parse', audited + '^{tree}').decode().strip(),
        'files': len(rows), 'files_without_third_party_and_generated': len(counted),
        'upstream_files': len(before), 'upstream_files_removed': sorted(set(before) - present),
        'by_scope': table(rows, 'scope'),
        'production_by_kind': table([row for row in rows if row['scope'] == 'production'], 'kind'),
        'production_by_layer': table([row for row in counted if row['scope'] == 'production'], 'layer'),
        'production_by_component': table([row for row in counted if row['scope'] == 'production'], 'component'),
        'python_functions': states,
        'confidence': dict(collections.Counter(row['confidence'] for row in rows)),
    }


def surviving_authors(rows, audited):
    """Who wrote the upstream lines that are still in production files: counts only, no names or addresses."""
    paths = [row['path'] for row in rows if row['scope'] == 'production' and row['upstream_lines']
             and row['category'] in ('P1', 'P2', 'P3')]

    def count(path):
        lines, own, author, commit = collections.Counter(), {}, '', ''
        for line in git('blame', '--porcelain', '-w', audited, '--', path).split(b'\n'):
            header = BLAME_HEADER.match(line)
            if header:
                commit = header.group(2)
            elif line.startswith(b'author-mail '):
                own[commit] = line[12:].decode('utf-8', 'replace').strip('<> \r').lower()
            elif line.startswith(b'\t') and line.strip():
                lines[own[commit]] += 1
        return lines

    with ThreadPoolExecutor(WORKERS) as pool:
        total = sum(pool.map(count, paths), collections.Counter())
    # The account of this project's owner did not contribute upstream.
    total = collections.Counter({mail: size for mail, size in total.items() if 'romanoff5' not in mail})
    every = sum(total.values())
    domains = ('@nccgroup.com', '@nccgroup.trust', '@isecpartners.com')
    company = sum(size for mail, size in total.items() if mail.endswith(domains))
    return {'files': len(paths), 'lines': every, 'author_addresses': len(total), 'lines_from_company_addresses': company,
            'largest_shares': [round(size / every, 3) for _, size in total.most_common(10)]}


FIELDS = ('path', 'component', 'layer', 'category', 'correspondence', 'upstream_path', 'loc', 'upstream_lines',
          'upstream_share', 'upstream_retained', 'upstream_lines_by_diff', 'nearest_share', 'nearest_path', 'confidence',
          'evidence', 'licence', 'disposition', 'interim', 'phase', 'notes')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--upstream', default=UPSTREAM)
    parser.add_argument('--audited', default='HEAD')
    parser.add_argument('--csv', type=Path, required=True)
    parser.add_argument('--json', type=Path, required=True)
    parser.add_argument('--authors', action='store_true', help='Also count the authors of surviving upstream lines (slow)')
    options = parser.parse_args()
    audited = git('rev-parse', options.audited + '^{commit}').decode().strip()
    git('merge-base', '--is-ancestor', options.upstream, audited)
    rows, functions, before = measure(options.upstream, audited)
    summary = summarize(rows, functions, before, options.upstream, audited)
    if options.authors:
        summary['surviving_authors'] = surviving_authors(rows, audited)
    with open(options.csv, 'w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, FIELDS, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        for row in rows:
            row['evidence'] = row['third_party'] or row['generated'] or row['correspondence']
            row['licence'] = licence_of(row)
            row['notes'], row['interim'] = assessed_as(row['path'])
            row['disposition'], row['phase'] = end_state(row), phase_of(row['path'], row['notes'])
            if row['category'] == 'P4':
                row['notes'] += '; independence review needed before reuse'
            if unread(row['path']):
                row['notes'] += '; content not read (AGENTS.md exclusion)'
            writer.writerow({**row, **{key: format(row[key], '.2f') for key in
                                       ('upstream_share', 'upstream_retained', 'nearest_share')}})
    waves = {}
    for row in rows:
        if row['disposition'] in ('REPLACE', 'INVESTIGATE'):
            cell = waves.setdefault(row['phase'], {'files': 0, 'loc': 0, 'upstream_lines': 0})
            for key, size in (('files', 1), ('loc', row['loc']), ('upstream_lines', row['upstream_lines'])):
                cell[key] += size
    summary['replacement_by_phase'] = waves
    summary['functions'] = [item for item in functions if item['path'].startswith('ScoutSuite/')]
    options.json.write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    shown = ('audited', 'files', 'replacement_by_phase', 'by_scope', 'python_functions', 'confidence', 'surviving_authors')
    print(json.dumps({key: summary[key] for key in shown if key in summary}, indent=1))


if __name__ == '__main__':
    main()
