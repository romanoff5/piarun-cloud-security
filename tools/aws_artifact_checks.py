"""The checks of the AWS-only artifact contract: allowlist, prohibited content, metadata, notices, imports."""
import ast
import configparser
import re

from tools.aws_artifact_contract import (DYNAMIC_IMPORTS, DIST_INFO_SUFFIXES, ENTRY_POINT_FILES, FORBIDDEN_IMPORTS,
                                         INHERITED_ENTRY_ROOTS, METADATA_NAMES, NOTICES, NOTICE_SUFFIXES,
                                         PAYLOAD_AREAS, PAYLOAD_ROOT_FILES, PAYLOAD_SUFFIXES, PROVIDER_FOLDERS,
                                         PROVIDER_PAYLOAD, PROHIBITED_DEPENDENCIES, PROHIBITED_PREFIX,
                                         WHEEL_DIST_INFO)

DEPENDENCY_NAME = re.compile(r'^([A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)')


def normalise(name):
    """PEP 503 normalisation: lower case, runs of -_. to one -."""
    return re.sub(r'[-_.]+', '-', name).lower()


def dependency_problems(requirements):
    """Offending requirement lines for prohibited dependencies, markers and extras included."""
    found = []
    for line in requirements:
        name = DEPENDENCY_NAME.match(line.strip())
        if not name:
            found.append(f'unparsable requirement: {line!r}')
            continue
        norm = normalise(name.group(1))
        if norm in PROHIBITED_DEPENDENCIES or PROHIBITED_PREFIX.match(norm):
            found.append(f'prohibited dependency: {line.strip()!r}')
    return found


def entry_point_problems(text):
    """Targets of entry_points.txt that point into the inherited runtime or an inactive provider."""
    parser = configparser.ConfigParser()
    try:
        parser.read_string(text)
    except configparser.Error as error:
        return [f'malformed entry_points.txt: {error}']
    found = []
    for section in parser.sections():
        for name, value in parser.items(section):
            target = value.split(':', 1)[0].split('.')[0]
            if target in INHERITED_ENTRY_ROOTS or target in PROVIDER_FOLDERS:
                found.append(f'prohibited entry point [{section}] {name} = {value!r}')
    return found


def _import_names(node):
    """The names imported by one AST node: absolute imports and from-imports only."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom) and not node.level:
        return [node.module or '']
    return []


def _dynamic_call(node):
    """The name of a dynamic import call, or an empty string. Only checks for the known dynamic import functions."""
    if not isinstance(node, ast.Call):
        return ''
    callee = getattr(node.func, 'id', '') or getattr(node.func, 'attr', '')
    return callee if callee in DYNAMIC_IMPORTS else ''


def import_problems(text):
    """Prohibited or dynamic imports in one Python source member, by static analysis only."""
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        return [f'unparsable Python source: {error}']
    found = []
    for node in ast.walk(tree):
        names = _import_names(node)
        if not names:
            if callee := _dynamic_call(node):
                found.append(f'line {node.lineno}: dynamic import {callee}()')
        for name in names:
            if name.split('.')[0] in FORBIDDEN_IMPORTS:
                found.append(f'line {node.lineno}: prohibited import {name!r}')
    return found


def _member_map(members):
    return {member['path']: member for member in members}


def payload_problems(members, format_name):
    """Payload paths that no allowlist rule permits, and prohibited provider/inherited content anywhere."""
    found = []
    for member in members:
        path = member['path']
        if _prohibited_prefix(path):
            found.append(f'prohibited payload path: {path!r}')
        elif not _allowed(path, format_name):
            found.append(f'unknown payload path: {path!r}')
    return found


def _prohibited_prefix(path):
    if any(path.startswith(prefix) for prefix in PROVIDER_PAYLOAD):
        return True
    parts = path.split('/')
    return any(parts[index] in PROVIDER_FOLDERS for index in range(len(parts) - 1))


def _allowed(path, format_name):
    """Wheel, sdist and manifest layouts differ; each format has its own set of permitted shapes."""
    if format_name == 'sdist':
        return _sdist_allowed(path)
    if path in PAYLOAD_ROOT_FILES or path in NOTICE_SUFFIXES:
        return True
    if any(path.startswith(area) for area in PAYLOAD_AREAS):
        return path.endswith(PAYLOAD_SUFFIXES)
    if format_name == 'wheel':
        return _wheel_allowed(path)
    return _manifest_allowed(path)


def _dist_notice(path):
    """A notice under a licenses/ folder: <root>/licenses/<notice> or <root>/dist-info/licenses/<notice>."""
    parts = path.split('/')
    return len(parts) == 3 and parts[-2] == 'licenses' and parts[-1] in NOTICE_SUFFIXES


def _wheel_allowed(path):
    if not WHEEL_DIST_INFO.match(path):
        return False
    return (path.rsplit('/', 1)[-1] in DIST_INFO_SUFFIXES or path.rsplit('/', 1)[-1] in NOTICE_SUFFIXES
            or _dist_notice(path))


def _sdist_allowed(path):
    """Paths are already stripped of the top-level folder by read_sdist, so use the same rules as wheel."""
    if path in PAYLOAD_ROOT_FILES or path in NOTICE_SUFFIXES or _dist_notice(path):
        return True
    if any(path.startswith(area) for area in PAYLOAD_AREAS):
        return path.endswith(PAYLOAD_SUFFIXES)
    return path.rsplit('/', 1)[-1] in DIST_INFO_SUFFIXES


def _manifest_allowed(path):
    """A directory export uses wheel-style paths, so the wheel rules apply to its dist-info entries."""
    return _wheel_allowed(path)


def metadata_problems(members, format_name):
    """METADATA/PKG-INFO requirements and entry points, plus the imports of the payload source members."""
    found, requirements, entry_points = [], [], []
    by_path = _member_map(members)
    wanted = 'METADATA' if format_name in ('wheel', 'manifest') else 'PKG-INFO'
    metadata = [path for path in sorted(by_path) if path.rsplit('/', 1)[-1] == wanted]
    if not metadata:
        found.append(f'no {wanted} found')
    for path in metadata:
        if by_path[path]['data'] is not None:
            requirements += dependency_problems(_text(by_path[path]['data']).splitlines())
    for path in sorted(by_path):
        tail = path.rsplit('/', 1)[-1]
        if tail in ENTRY_POINT_FILES and by_path[path]['data'] is not None:
            entry_points += entry_point_problems(_text(by_path[path]['data']))
        elif tail.endswith('.py') and _is_payload(path) and by_path[path]['data'] is not None:
            found += [f'{path}: {problem}' for problem in import_problems(_text(by_path[path]['data']))]
    return found + requirements + entry_points


def _is_payload(path):
    return path in PAYLOAD_ROOT_FILES or any(path.startswith(area) for area in PAYLOAD_AREAS)


def _text(data):
    return data.decode('utf-8', errors='replace')


def notice_problems(members, format_name):
    """The mandatory notices at their format-specific locations. A same-named file elsewhere does not count."""
    found = []
    for notice in NOTICES:
        if not any(_is_notice(member['path'], notice, format_name) for member in members):
            found.append(f'missing mandatory notice: {notice!r}')
    return found


def _is_notice(path, notice, format_name):
    """Paths are already stripped of the sdist top-level folder, so all formats use the same check."""
    return path == notice