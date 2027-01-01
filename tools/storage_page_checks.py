"""Checks of the resource pages of storage and databases (ticket 42, step 4), for tools/verify_resource_pages.py."""
from tools.report_frame import shows_theme
from tools.report_frame_checks import check, equal
from tools.resource_page_checks import HOSTILE, text_of
from tools.verify_report_design import AUDIT, WIDTHS
from tools.storage_page_values import (
    ALL_HOSTILE, ANSWERED, BUCKETS, MALFORMED, REFUSED, RICH, RICH_LINES, WITH_CHANGES,
)


def storage_types():
    from piarun.report.resource_types import read_declarations
    services = ('dynamodb', 'elasticache', 'rds', 'redshift', 's3')
    return [path for path in read_declarations()['aws'] if path.split('.')[1] in services]


def rich_bucket(page):
    """A bucket with everything that a collector can store. Gives the way to it."""
    names = page.evaluate(RICH)
    text = text_of(page, '.'.join([*names, 'view']))
    for line in RICH_LINES:
        check(line in text, f'{line!r} is not in {text}')
    check('No candidate edge established' not in text, 'a bucket with a candidate says that there is none')
    former = page.evaluate('fieldsOf', [BUCKETS, names])
    new = page.evaluate('newFieldsOf', [BUCKETS, names])
    needed = [field for field, seen in former.items() if seen in ('shown', 'closed')]
    equal(sorted(field for field in needed if new.get(field) != 'page'), [], 'fields that the page of a full bucket lost')
    equal([field for field, place in new.items() if place == 'missing'], [], 'fields of a full bucket that are nowhere')
    page.evaluate("address => { location.hash = address }", '.'.join([*names, 'view']))
    page.click('role=link[name="RoleName-11"] >> nth=0')
    page.wait_for_function("document.querySelector('#report-title').textContent === 'IAM Roles'")
    return names


def names_from_server(page, results):
    """The report server sends the names behind the IDs of holders. If the list is too large for it, the page has the IDs."""
    role, policy = (next(iter(results['services']['iam'][kind])) for kind in ('roles', 'policies'))

    def with_holder(route):
        answer = route.fetch()
        buckets = answer.json()
        next(iter(buckets['data'].values()))['roles'] = {role: {'policies': {policy: {'condition': None}}}}
        route.fulfill(response=answer, json=buckets)
    page.route('**/full?key=*buckets', with_holder)
    names = [results['services']['iam'][kind][key]['name'] for kind, key in (('roles', role), ('policies', policy))]
    check(' '.join([*names, 'false']) in text_of(page, BUCKETS), 'the names of a role and its policy from the server')
    page.route('**/full?key=*roles', lambda route: route.fulfill(status=413))
    check(f'{role} {names[1]} false' in text_of(page, BUCKETS), 'the ID of a role whose name is too much for the server')


def words_for_gaps(page, results):
    """What AWS refused, what it answered, and what the results do not have look different."""
    from tests.pages.fields import example
    for cases in (REFUSED, ANSWERED):
        for path, (changes, lines) in cases.items():
            names = example(results, path)
            before = page.evaluate('names => JSON.stringify(names.reduce((node, name) => node[name], runResults))', names)
            page.evaluate(WITH_CHANGES, [names, changes])
            text = text_of(page, '.'.join([*names, 'view']))
            for line in lines:
                check(line in text, f'{path}: {line!r} is not in {text}')
            check(cases is REFUSED or 'Not read' not in text, f'{path}: an answer looks like a gap in {text}')
            page.evaluate("""([names, text]) => {
                names.slice(0, -1).reduce((node, name) => node[name], runResults)[names.at(-1)] = JSON.parse(text)
            }""", [names, before])


def malformed_values(page, results):
    from tests.pages.fields import example
    for path in storage_types():
        equal(page.evaluate(MALFORMED, [path, example(results, path)]), [], f'{path}: values that the page does not say')


def both_themes(page, address):
    """Contrast, names and sizes of controls, in both themes and at every width."""
    page.emulate_media(reduced_motion='reduce')  # Otherwise colours still change while they are measured.
    for theme in ('light', 'dark'):
        page.evaluate('name => Piarun.setDark(name === "dark")', theme)
        check(shows_theme(page, theme), f'the page does not have the colours of the {theme} theme')
        for width in WIDTHS:
            page.set_viewport_size({'width': width, 'height': 900})
            text_of(page, address)
            page.evaluate("document.querySelectorAll('#report-page details').forEach(part => { part.open = true })")
            equal(page.evaluate(AUDIT), [], f'{address}, {theme}, {width} pixels')
            fits = page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            check(fits, f'{address} is wider than {width} pixels')


def hostile_storage(page, results):
    """Every text and name of these resources is hostile, and the page has no element, address or script of it."""
    from tests.pages.fields import example
    for path in storage_types():
        names = example(results, path)
        page.evaluate(ALL_HOSTILE, [names, HOSTILE])
        text_of(page, '.'.join([*names, 'view']))
        page.evaluate("document.querySelectorAll('#report-page details').forEach(part => { part.open = true })")
        page.wait_for_function("document.querySelectorAll('#report-page details > summary:only-child').length === 0")
        check(HOSTILE in page.locator('#report-page article').inner_text(), f'{path}: the value is missing')
        equal(page.evaluate("""[typeof window.__scoutXss, document.querySelectorAll('#report-page :is(img, script)').length,
            [...document.querySelectorAll('#report-page a')].filter(a => !a.getAttribute('href').startsWith('#')).length]"""),
              ['undefined', 0, 0], path)
