"""Checks of the resource pages that piarun.report draws itself (ticket 42), in an installed browser.

    python -B tools/verify_resource_pages.py

tools/verify_page_fields.py compares the fields of every type with the former pages. Synthetic AWS reports only.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.report_frame_checks import check, equal  # noqa: E402
from tools.report_server import served  # noqa: E402
from tools.resource_page_checks import (  # noqa: E402
    QUEUES, REGION, SNAPSHOTS, SUBNETS, TOPICS, hostile_values, not_read, read_scripts, states, text_of)
from tools.storage_page_checks import (  # noqa: E402
    both_themes, names_from_server, rich_bucket, storage_types, words_for_gaps)
from tools.verify_old_pages import opened, results_of  # noqa: E402
from tools.verify_report_e2e import _launch  # noqa: E402

# With the parts that only some pages have: lists in lists, closed documents, links, tables and values of other services.
ONE_OF_EACH_KIND = ('services.ec2.regions.id.vpcs.id.security_groups', 'services.iam.permissions', 'services.vpc.regions.id.vpcs.id.network_acls')
SERVICES = ['sqs', 'sns', 'ec2', 'rds', 'vpc', 'dynamodb', 'elasticache', 'redshift', 's3', 'iam', 'backup']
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


# The time since a moment of the scan: days, or a rounded age with its name in front. The two reports are some seconds apart.
AGE = re.compile(r'\d+\.\d{3,}|(?P<name>; age (?:hours|\(min(?:utes)?\)): )\d+(?:\.\d+)?')


def without_ages(text):
    return AGE.sub(lambda age: (age['name'] or '') + 'some time', text)


def same_from_server(made, results, types):
    """The pages from the report server have the same text as from a file, also if it refuses to send all resources at once."""
    from playwright.sync_api import sync_playwright
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile, sync_playwright() as playwright, \
            served(made['server']) as url:
        browser = _launch(playwright, profile)
        file = opened(browser, made['file'].as_uri(), problems)
        for limited in (False, True):
            page = opened(browser, url, problems)
            if limited:
                page.route('**/full?key=*topics', lambda route: route.fulfill(status=413))
            for path in types if not limited else [path for path in types if path in (TOPICS, *storage_types())]:
                texts = [without_ages(text_of(tab, path)) for tab in (page, file)]
                equal(texts[0], texts[1], f'{path} from the server')
            if not limited and TOPICS in types:
                names_from_server(page, results)
            page.close()
        browser.close()
    equal(problems, [], 'requests to others')


def from_file(made, results):
    """Values of these pages depend on which services were read, so this scan has only SERVICES."""
    from playwright.sync_api import sync_playwright
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile, sync_playwright() as playwright:
        browser = _launch(playwright, profile)
        page = opened(browser, made['some'].as_uri(), problems)
        page.set_default_timeout(10000)
        read_scripts(page)
        states(page, results)
        places(page, results)
        controls(page)
        words_for_gaps(page, results)
        both_themes(page, ['.'.join([*rich_bucket(page), 'view']), *ONE_OF_EACH_KIND])
        hostile_values(page)
        broken_declarations(page)
        not_read(opened(browser, made['refused'].as_uri(), problems))
        browser.close()
    equal(problems, [], 'requests to others')


def main():
    from piarun.report.resource_types import read_declarations
    from tests.pages.fields import example
    from tests.pages.reports import refused, written
    with tempfile.TemporaryDirectory(prefix='resource-pages-', ignore_cleanup_errors=True) as directory:
        made = written(Path(directory), {'some': (SERVICES, {}), 'file': (None, {}), 'server': (None, {'result_format': 'sqlite'})})
        (target := Path(directory) / 'refused').mkdir()
        refused(target)
        made['refused'] = next(target.glob('*.html'))
        results = results_of(made['file'])
        types = [path for path in read_declarations()['aws'] if example(results, path)]
        with ThreadPoolExecutor(4) as executor:
            work = [executor.submit(from_file, made, results_of(made['some'])),
                    *(executor.submit(same_from_server, made, results, types[part::3]) for part in range(3))]
            for done in work:
                done.result()
    print(f'Resource pages: values, addresses, themes, and {len(types)} types from the report server PASSED')


if __name__ == '__main__':
    main()
