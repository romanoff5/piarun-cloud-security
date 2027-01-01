"""Checks of the resource pages that piarun.report draws itself (ticket 42), in an installed browser.

    python -B tools/verify_resource_pages.py

The requirement is the list of fields that the former pages show, tests/data/page-fields.json. Synthetic AWS reports only.
"""
import contextlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.report_frame_checks import check, equal  # noqa: E402
from tools.report_server import served  # noqa: E402
from tools.resource_page_checks import (  # noqa: E402
    QUEUES, REGION, SNAPSHOTS, SUBNETS, TOPICS, every_field, hostile_values, not_read, states, text_of)
from tools.storage_page_checks import (  # noqa: E402
    both_themes, hostile_storage, malformed_values, names_from_server, rich_bucket, storage_types, words_for_gaps)
from tools.verify_old_pages import opened, results_of  # noqa: E402
from tools.verify_report_e2e import _launch  # noqa: E402

NO_RESOURCE = 'The report has no details for this page.'


def places(page, results):
    """An address names every resource, those of a Region or a VPC, or a single one."""
    regions = results['services']['rds']['regions'][REGION]['vpcs']
    vpc = sorted(regions)[1]
    key, group = next(iter(regions[vpc]['subnet_groups'].items()))
    start = f'services.rds.regions.{REGION}.vpcs'
    for address, number in ((SUBNETS, len(regions)), (start + '.id.subnet_groups', len(regions)),
                            (f'{start}.{vpc}.subnet_groups', 1), (f'{start}.{vpc}.subnet_groups.{key}.view', 1)):
        text = text_of(page, address)
        equal(text.count('Attributes ARN:'), number, address)
        check(group['name'] in text and text.startswith(f'Show all {len(regions)} '), address)
    check(NO_RESOURCE in text_of(page, f'{start}.{vpc}.subnet_groups.nosuch.view'), 'an unknown resource')
    check('nothing to show here' in text_of(page, f'{start}.nosuch.subnet_groups'), 'an unknown VPC')


def controls(page):
    """Hide a Region and show it again; open a closed part with the keyboard; follow the link to a volume."""
    text_of(page, SNAPSHOTS)
    shown = page.locator('#report-page article')
    before = shown.count()
    page.click(f'role=button[name="Hide group {REGION}"]')
    equal(shown.filter(visible=True).count(), 0, 'resources of a hidden Region')
    page.click('role=link[name="Show all"]')
    equal(shown.filter(visible=True).count(), before, 'resources after "Show all"')
    page.evaluate('address => { location.hash = address }', TOPICS)
    part = page.locator('#report-page summary', has_text='Access Control Policy').first
    part.focus()
    page.keyboard.press('Enter')
    page.wait_for_selector('#report-page pre')
    check('"aws:SecureTransport": "true"' in page.locator('#report-page pre').first.inner_text(), 'the policy')
    text_of(page, SNAPSHOTS)
    page.click('role=link[name=/^vol-/] >> nth=0')
    page.wait_for_function("document.querySelector('#report-title').textContent === 'EC2 Volumes'")
    check(page.is_visible('role=button[name="CSV"]'), 'the files of a page')


def broken_declarations(page):
    """A page whose declaration is damaged says so. Without the file of the declarations, the other pages are used."""
    page.evaluate("Piarun.resourceTypes.aws['services.sqs.regions.id.queues'].sections[0].kind = 'html'; 0")
    text = text_of(page, QUEUES)
    check('This page cannot be shown.' in text and 'unknown kind "html"' in text, text)
    page.evaluate('delete Piarun.resourceTypes; 0')
    check('Region: eu-west-1' in text_of(page, TOPICS), 'no page without the file of the declarations')


def from_server(browser, file, stored, problems, results):
    """The same pages from the report server, also if it refuses to send all resources at once."""
    with served(stored) as url:
        for limited in (False, True):
            page = opened(browser, url, problems)
            if limited:
                page.route('**/full?key=*topics', lambda route: route.fulfill(status=413))
            for path in (TOPICS, *storage_types()):
                equal(text_of(page, path), text_of(file, path), f'{path} from the server')
            if not limited:
                names_from_server(page, results)
            page.close()


def main():
    from playwright.sync_api import sync_playwright
    from tests.pages.reports import generated, refused
    services = ['sqs', 'sns', 'ec2', 'rds', 'vpc', 'dynamodb', 'elasticache', 'redshift', 's3', 'iam', 'backup']
    with tempfile.TemporaryDirectory(prefix='resource-pages-', ignore_cleanup_errors=True) as directory, \
            contextlib.ExitStack() as stack:
        made = []
        for name, scan in (('file', lambda target: generated(target, services)), ('refused', refused), (
                'server', lambda target: generated(target, services, result_format='sqlite'))):
            target = Path(directory) / name
            target.mkdir()
            scan(target)
            made.append(next(target.glob('*.html')))
        browser, problems = _launch(stack.enter_context(sync_playwright()), Path(directory) / 'browser'), []
        page, results = opened(browser, made[0].as_uri(), problems), results_of(made[0])
        page.set_default_timeout(10000)
        number = every_field(page, results)
        states(page, results)
        places(page, results)
        controls(page)
        from_server(browser, page, made[2], problems, results)
        malformed_values(page, results)
        words_for_gaps(page, results)
        both_themes(page, '.'.join([*rich_bucket(page), 'view']))
        hostile_values(page)
        hostile_storage(page, results)
        broken_declarations(page)
        not_read(opened(browser, made[1].as_uri(), problems))
        browser.close()
    equal(problems, [], 'requests to others')
    print(f'Resource pages: {number} types PASSED')


if __name__ == '__main__':
    main()
