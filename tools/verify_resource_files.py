"""Checks of the CSV and JSON files of the resource pages that piarun.report draws (ticket 42), in an installed browser.

    python -B tools/verify_resource_files.py

The same report also has the former pages. Their files are the requirement. Synthetic AWS reports only.
"""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import csv
import io
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.report_frame_checks import check, equal  # noqa: E402
from tools.report_server import served  # noqa: E402
from tools.resource_page_checks import QUEUES, REGION, SUBNETS, TOPICS  # noqa: E402
from tools.verify_old_pages import READ, opened, results_of  # noqa: E402
from tools.verify_report_e2e import _launch  # noqa: E402

TABLES = ('id', 'advanced', 'organization', 'summaries')
# The former pages took these for lists, and their files had the letters of the values.
NO_FORMER_FILE = ('services.iam.password_policy', 'services.identitycenter.organization_coverage')
EVERY_FORM = ('sqs', 'sns', 'ec2', 'rds', 'vpc', 'dynamodb', 'elasticache', 'redshift', 's3')
PLACES = {'regions': 'Region', 'vpcs': 'VPC'}
FORMER = """async path => {
    const files = {}
    for (const format of ['CSV', 'JSON']) {
        window.file = null
        await Piarun.pages.save(path, format.toLowerCase())
        for (let tries = 0; tries < 200 && !window.file; tries += 1) await new Promise(done => setTimeout(done, 10))
        files[format] = [window.file.name, await window.file.content.text(), window.file.content.type]
    }
    return files
}"""
# Each kind of value, names that are formulas, and a queue with the same name in another Region.
ODD = """() => {
    const {regions} = runResults.services.sqs, [name] = Object.keys(regions['eu-west-1'].queues)
    const odd = {...regions['eu-west-1'].queues[name], f: false, n: null, zero: 0, less: -5, large: 1e21, empty: '', spaces: '  ', formula: '=1+1',
        '=cmd': 'x', '-"a",b': '+a', at: '@a', tab: '\\t=1', lines: 'a\\r\\nb', quote: 'a"b,c', back: 'a\\\\b', list: ['=x', 1], none: [], object: {},
        deep: {a: [null, true]}, other: 'é💡', lead: ' =1', constructor: 'c', 2: 'two', ['__proto__']: {a: 1}}
    regions['eu-west-1'].queues = {[name]: odd, second: {name: 'second', only: 'here', f: true, Policy: 'text'}}
    regions['us-east-1'] = {id: 'us-east-1', queues: {[name]: {...odd, arn: 'other'}, 'a/b:*?': {1: 'one'}}}
    regions['sa-east-1'] = {id: 'sa-east-1', queues: {}}
}"""


def addresses(results, where):
    """Each type: all resources, and a single one. The services of EVERY_FORM also have the resources of each place."""
    from piarun.report.resource_types import read_declarations
    from tests.pages.fields import example
    for path in read_declarations()['aws']:
        if not (names := example(results, path)):
            continue
        parts = path.split('.')
        places = [number for number, part in enumerate(parts) if part == 'id']
        yield path
        if '.'.join(names) == path:  # A page about one object.
            continue
        every_form = parts[1] in EVERY_FORM
        if every_form:
            yield from ('.'.join([*names[:number + 1], *parts[number + 1:]]) for number in places)
        if every_form or where == 'file':  # The report server sends the same resource for all of them.
            yield '.'.join([*names, 'view'])


def table(text, name):
    """(names of the columns, rows) of a file. In JSON each resource has its own names."""
    if name == 'JSON':
        resources = json.loads(text)
        return list(dict.fromkeys(field for resource in resources for field in resource)), resources
    columns, *rows = csv.reader(io.StringIO(text))
    return columns, [dict(zip(columns, row, strict=True)) for row in rows]


def without_places(new, former, address):
    """The rows of a new file without the places of each resource, which the former one does not have."""
    parts = ['address', *(PLACES.get(part, part) for part in address.split('.'))]
    added = {name for name in new[0] if name not in former[0]}
    check({name.removesuffix(' (place)') for name in added} <= set(parts), f'{address}: {added} are no places')
    return [name for name in new[0] if name not in added], [
        {name: value for name, value in row.items() if name not in added} for row in new[1]]


def saved(page, address):
    """{format: (name, text, media type)} of the files that the buttons of a page save."""
    page.evaluate("address => { location.hash = location.hash.slice(1) === address ? '' : location.hash }", address)
    files = page.evaluate(READ, [address, True])['files']
    return {name: (*file, page.evaluate('window.file.content.type') if name == 'JSON' else None) for name, file in files.items()}


def same_as_former(page, paths, where):
    for address in paths:
        new, former = saved(page, address), page.evaluate(FORMER, address)
        equal(sorted(new), ['CSV', 'JSON'], f'{where}: files of {address}')
        if address in NO_FORMER_FILE:
            check(len(json.loads(new['JSON'][1])) == 1, f'{where}: {address} is one object')
            continue
        for name, (file, text, media) in former.items():
            check(right_name(new[name][0], file, address), f'{where}: the name {new[name][0]} instead of {file}')
            before = table(text, name)
            equal(without_places(table(new[name][1], name), before, address), before, f'{where}: {name} of {address}')
        equal(new['JSON'][2], former['JSON'][2], f'{where}: kind of {address}')


def right_name(new, former, address):
    """Whether the name of a file has the service, the type and what the former name says: the last place, or "id" for any.
    TABLES have more than one type. The new name has the type instead. Some names are too long, or no system takes them."""
    [service, *_], (place, _, ending) = address.split('.')[1:], former.rpartition('.')
    return new.startswith(service + '-') and new.endswith('.' + ending) and (
        place in TABLES or re.sub(r'[^\w.-]', '_', place)[:20] in new)


def odd_values(page, results):
    page.evaluate(ODD)
    name = next(iter(results['services']['sqs']['regions'][REGION]['queues']))
    start = 'services.sqs.regions.'
    same_as_former(page, [QUEUES, *(f'{start}{region}.queues' for region in (REGION, 'us-east-1', 'sa-east-1')),
                          f'{start}us-east-1.queues.{name}.view'], 'odd values')
    equal(saved(page, f'{start}us-east-1.queues.a/b:*?.view')['CSV'][0], 'sqs-queues-us-east-1-a_b___.csv', 'a name that no system takes')
    equal(saved(page, QUEUES)['JSON'][0], 'sqs-queues.json', 'the file of a whole type')
    page.evaluate('delete Piarun.pages; 0')
    check('us-east-1' not in saved(page, f'{start}{REGION}.queues')['CSV'][1], 'the files need the former pages')


def places(page, results):
    """Region and VPC of each resource, as the results have them."""
    vpcs = results['services']['rds']['regions'][REGION]['vpcs']
    expected = [(REGION, vpc, group['ARN']) for vpc, content in vpcs.items() for group in content['subnet_groups'].values()]
    files = saved(page, SUBNETS)
    rows = list(csv.DictReader(io.StringIO(files['CSV'][1])))
    for found in (rows, json.loads(files['JSON'][1])):
        equal([(row['Region'], row['VPC'], row['ARN']) for row in found], expected, 'the places of the resources')


def _last_alone(route):
    """The answer of the server, as if its last entry were too large for it."""
    answer = route.fetch()
    part = answer.json()['data']
    *entries, (last, _) = part['entries']
    route.fulfill(response=answer, json={'data': {**part, 'entries': entries, 'large': last}})


def without_a_part(page):
    """An answer that is too large is asked for in parts. If one of them fails, there is no file, and the message names it."""
    whole = saved(page, TOPICS)
    last = page.evaluate("async () => (await (await fetch('data?key=services¤sns¤regions¤eu-west-1¤topics')).json()).data.keys.at(-1)")
    page.route('**/full?key=*topics', lambda route: route.fulfill(status=413))  # The former pages give up here.
    equal(saved(page, TOPICS), whole, 'the files of an answer that is too large')
    page.route('**/part?key=*topics&start=0', _last_alone)
    equal(saved(page, TOPICS), whole, 'the files of a resource that is too large')
    page.route(f'**/part?key=*{last}&start=0', lambda route: route.fulfill(status=500))
    files = saved(page, TOPICS)
    text = page.locator('#report-page').inner_text()
    equal(files, {}, 'a file without one of its resources')
    check('This page cannot be shown.' in text and f'topics.{last}' in text and '500' in text, text)


def checked(made, paths, where, more):
    """Compares the files of these addresses in a browser of their own. more: other checks in this report."""
    from playwright.sync_api import sync_playwright
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile, contextlib.ExitStack() as stack:
        browser = _launch(stack.enter_context(sync_playwright()), Path(profile))
        address = made.as_uri() if where == 'file' else stack.enter_context(served(made))
        page = opened(browser, address, problems)
        same_as_former(page, paths, where)
        for check_more in more:
            check_more(page)
        browser.close()
    equal(problems, [], 'requests to others')


def main():
    from tests.pages.reports import written
    with tempfile.TemporaryDirectory(prefix='resource-files-', ignore_cleanup_errors=True) as directory:
        made = written(Path(directory), {'file': (None, {}), 'server': (None, {'result_format': 'sqlite'})})
        results = results_of(made['file'])
        paths = {where: list(addresses(results, where)) for where in made}
        more = {('file', 0): [lambda page: places(page, results), lambda page: odd_values(page, results)],
                ('server', 0): [without_a_part]}
        browsers = {'file': 1, 'server': 3}  # The server takes longer.
        with ThreadPoolExecutor(4) as executor:
            work = [executor.submit(checked, made[where], paths[where][part::number], where, more.get((where, part), ()))
                    for where, number in browsers.items() for part in range(number)]
            for done in work:
                done.result()
    print(f'Resource files: {sum(map(len, paths.values()))} addresses from a file and from the report server PASSED')


if __name__ == '__main__':
    main()
