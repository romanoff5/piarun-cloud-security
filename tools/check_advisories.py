"""Fail when a pinned Python or bundled JavaScript package has a known advisory.

Reads the pins in constraints/*.txt and the npm packages in report_assets.json and
asks the public OSV database (https://osv.dev) about them. Only public package names
and versions are sent. This is an online check, separate from the offline gates.

An accepted advisory needs an entry in advisory_exceptions.json with a reason and an
expiry date. Expired and unused exceptions fail too, so accepted risk stays reviewed.
"""

import argparse
import datetime
import json
from pathlib import Path
import re
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
API = 'https://api.osv.dev/v1/'
PIN = re.compile(r'^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)')
BATCH = 500


def normalize(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def collect_packages(root=ROOT):
    """Every distinct (ecosystem, name, version) that the fork installs or ships."""
    packages = set()
    for path in sorted((root / 'constraints').glob('*.txt')):
        for line in path.read_text(encoding='utf-8').splitlines():
            match = PIN.match(line.strip())
            if match:
                packages.add(('PyPI', normalize(match.group(1)), match.group(2)))
    assets = json.loads((root / 'tools' / 'report_assets.json').read_text(encoding='utf-8'))
    packages.update(('npm', name, entry['version']) for name, entry in assets['packages'].items())
    return sorted(packages)


def request(path, payload=None):
    body = None if payload is None else json.dumps(payload).encode('utf-8')
    call = urllib.request.Request(API + path, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(call, timeout=60) as response:
        return json.loads(response.read())


def find_advisories(packages, fetch=request):
    """Return {package: {advisory id: set of all its ids}}, following every result page."""
    found = {}
    pending = [(package, None) for package in packages]
    while pending:
        batch, pending = pending[:BATCH], pending[BATCH:]
        queries = []
        for (ecosystem, name, version), token in batch:
            query = {'package': {'ecosystem': ecosystem, 'name': name}, 'version': version}
            if token:
                query['page_token'] = token
            queries.append(query)
        results = fetch('querybatch', {'queries': queries})['results']
        if len(results) != len(batch):
            raise RuntimeError('Incomplete advisory response')
        for (package, _), result in zip(batch, results):
            for entry in result.get('vulns') or []:
                found.setdefault(package, {})[entry['id']] = None
            if result.get('next_page_token'):
                pending.append((package, result['next_page_token']))
    details = {}
    for advisories in found.values():
        for identifier in advisories:
            if identifier not in details:
                details[identifier] = fetch('vulns/' + identifier)
    return {package: {identifier: {identifier, *(details[identifier].get('aliases') or [])}
                      for identifier in advisories if not details[identifier].get('withdrawn')}
            for package, advisories in found.items()}


def evaluate(found, exceptions, today):
    """Return the problems: unaccepted advisories, and expired or unused exceptions."""
    problems, used = [], set()
    for (ecosystem, name, version), advisories in sorted(found.items()):
        reported = set()
        for identifier, names in sorted(advisories.items()):
            matching = [index for index, item in enumerate(exceptions)
                        if item['ecosystem'] == ecosystem and item['package'] == name and item['id'] in names]
            used.update(matching)
            if not matching and reported.isdisjoint(names):
                reported.update(names)  # Databases list one advisory under several ids.
                problems.append('{} {} {}: {}'.format(ecosystem, name, version, ', '.join(sorted(names))))
    for index, item in enumerate(exceptions):
        label = '{} {}'.format(item['package'], item['id'])
        if not item.get('reason'):
            problems.append('Exception without a reason: ' + label)
        if datetime.date.fromisoformat(item['expires']) < today:
            problems.append('Expired exception ({}): {}'.format(item['expires'], label))
        if index not in used:
            problems.append('Unused exception, remove it: ' + label)
    return problems


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    packages = collect_packages()
    exceptions = json.loads((ROOT / 'tools' / 'advisory_exceptions.json').read_text(encoding='utf-8'))['exceptions']
    problems = evaluate(find_advisories(packages), exceptions, datetime.datetime.now(datetime.timezone.utc).date())
    if problems:
        raise SystemExit('Dependency advisories need action:\n' + '\n'.join(problems))
    print('No unaccepted advisories: {} packages checked, {} dated exceptions'.format(len(packages), len(exceptions)))


if __name__ == '__main__':
    main()
