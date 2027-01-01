"""Checks of the CSV and JSON files of the resource pages that piarun.report draws (ticket 42), in an installed browser.

    python -B tools/verify_resource_files.py

The same report also has the former pages. Their files are the requirement. Synthetic AWS reports only.
"""
import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.report_frame_checks import check, equal  # noqa: E402
from tools.report_server import served  # noqa: E402
from tools.resource_page_checks import QUEUES, REGION, SUBNETS, TOPICS  # noqa: E402
from tools.verify_old_pages import READ, opened, results_of  # noqa: E402
from tools.verify_report_e2e import _launch  # noqa: E402

PLACES = ('Region', 'VPC')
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


def addresses(results):
    """The three forms of an address for each type: all resources, those of a place, and a single one."""
    from piarun.report.resource_types import read_declarations
    from tests.pages.fields import example
    for path in read_declarations()['aws']:
        names, parts = example(results, path), path.split('.')
        places = [number for number, part in enumerate(parts) if part == 'id']
        yield path
        yield from ('.'.join([*names[:number + 1], *parts[number + 1:]]) for number in places)
        yield '.'.join([*names, 'view'])


def content(text, name):
    """What of a file is compared with the former one: everything except the places of each resource, which only a new one has."""
    if name == 'JSON':
        return [{key: value for key, value in resource.items() if key not in PLACES} for resource in json.loads(text)]
    rows = list(csv.reader(io.StringIO(text)))
    return [[cell for column, cell in zip(rows[0], row, strict=True) if column not in PLACES] for row in rows]


def saved(page, address):
    """{format: (name, text, media type)} of the files that the buttons of a page save."""
    page.evaluate("address => { location.hash = location.hash.slice(1) === address ? '' : location.hash }", address)
    files = page.evaluate(READ, [address, True])['files']
    return {name: (*file, page.evaluate('window.file.content.type') if name == 'JSON' else None) for name, file in files.items()}


def same_as_former(page, paths, where):
    for address in paths:
        new, former = saved(page, address), page.evaluate(FORMER, address)
        equal(sorted(new), ['CSV', 'JSON'], f'{where}: files of {address}')
        for name, (file, text, media) in former.items():
            check(right_name(new[name][0], file, address), f'{where}: the name {new[name][0]} instead of {file}')
            equal(content(new[name][1], name), content(text, name), f'{where}: {name} of {address}')
        equal(new['JSON'][2], former['JSON'][2], f'{where}: kind of {address}')


def right_name(new, former, address):
    """Whether the name of a file has the service, the type and what the former name says: the last place, or "id" for any."""
    [service, *_], (place, _, ending) = address.split('.')[1:], former.rpartition('.')
    return new.startswith(service + '-') and new.endswith('.' + ending) and (place == 'id' or place in new)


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


def without_a_part(page):
    """An answer that is too large is asked for in parts. If one of them fails, there is no file, and the message names it."""
    whole = saved(page, TOPICS)
    last = page.evaluate("async () => (await (await fetch('data?key=services¤sns¤regions¤eu-west-1¤topics')).json()).data.keys.at(-1)")
    page.route('**/full?key=*topics', lambda route: route.fulfill(status=413))  # The former pages give up here.
    equal(saved(page, TOPICS), whole, 'the files of an answer that is too large')
    page.route(f'**/full?key=*{last}', lambda route: route.fulfill(status=500))
    files = saved(page, TOPICS)
    text = page.locator('#report-page').inner_text()
    equal(files, {}, 'a file without one of its resources')
    check('This page cannot be shown.' in text and f'topics.{last}' in text and '500' in text, text)


def main():
    from playwright.sync_api import sync_playwright
    from tests.pages.reports import generated
    services, made = ['sqs', 'sns', 'ec2', 'rds', 'vpc', 'dynamodb', 'elasticache', 'redshift', 's3'], {}
    with tempfile.TemporaryDirectory(prefix='resource-files-', ignore_cleanup_errors=True) as directory, \
            contextlib.ExitStack() as stack:
        for name, options in {'file': {}, 'server': {'result_format': 'sqlite'}}.items():
            (target := Path(directory) / name).mkdir()
            generated(target, services, **options)
            made[name] = next(target.glob('*.html'))
        browser, problems = _launch(stack.enter_context(sync_playwright()), Path(directory) / 'browser'), []
        results = results_of(made['file'])
        page = opened(browser, made['file'].as_uri(), problems)
        paths = list(addresses(results))
        same_as_former(page, paths, 'file')
        places(page, results)
        odd_values(page, results)
        other = opened(browser, stack.enter_context(served(made['server'])), problems)
        same_as_former(other, paths, 'server')
        without_a_part(other)
        browser.close()
    equal(problems, [], 'requests to others')
    print(f'Resource files: {len(paths)} addresses from a file and from the report server PASSED')


if __name__ == '__main__':
    main()
