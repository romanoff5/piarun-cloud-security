"""How the resource pages of piarun.report show a value, or that there is none, for tools/verify_resource_pages.py."""
from pathlib import Path

from tools.report_frame_checks import check, equal
from tools.verify_old_pages import READ

ROOT = Path(__file__).resolve().parents[1]
TOPICS, QUEUES = 'services.sns.regions.id.topics', 'services.sqs.regions.id.queues'
SNAPSHOTS, SUBNETS = 'services.ec2.regions.id.snapshots', 'services.rds.regions.id.vpcs.id.subnet_groups'
REGION = 'eu-west-1'
HOSTILE = '<img src=x onerror="window.__scoutXss = 1">{{x}}</li><script>window.__scoutXss = 1</script>'
OTHER_ADDRESS = """address => decodeURIComponent(location.hash) !== `#${address}` || new Promise(done => {
    addEventListener('hashchange', done, {once: true})
    location.hash = ''
}).then(() => true)"""


def text_of(page, address):
    page.evaluate(OTHER_ADDRESS, address)  # Without a change of the address nothing would be drawn.
    return page.evaluate(READ, [address, False])['text']


def every_field(page, results):
    """What a reader sees on a former page is on the new one, and every other field is in "All fields"."""
    from piarun.report.resource_types import read_declarations
    from tests.pages.fields import example, recorded
    page.evaluate((ROOT / 'tests/pages/fields.js').read_text(encoding='utf-8') + 'null')
    page.evaluate((ROOT / 'tests/pages/new_pages.js').read_text(encoding='utf-8') + 'null')
    former, types = recorded(), read_declarations()['aws']
    for path in types:
        found = page.evaluate('newFieldsOf', [path, example(results, path)])
        needed = {*former[path]['shown'], *former[path]['closed']}
        equal(sorted(field for field in needed if found.get(field) != 'page'), [], f'{path}: fields that the page lost')
        equal([field for field, place in found.items() if place == 'missing'], [], f'{path}: fields that are nowhere')
    return len(types)


def states(page, results):
    """Not read, not in the results, no value, empty, false and 0 look different."""
    from tests.pages.fields import example
    values = [None, '', [], {}, False, 0, 'false', HOSTILE]
    names = example(results, SNAPSHOTS)
    lines = page.evaluate('linesWith', [SNAPSHOTS, names, 'description', 'Description:', values])
    equal(lines, ['Description: ' + text for text in (
        'None', '(empty)', '(empty list)', '(empty)', 'false', '0', 'false', HOSTILE, 'Not in the results')], 'a text')
    lines = page.evaluate('linesWith', [SNAPSHOTS, names, 'encrypted', 'Encryption:', [True, False, None, 'odd']])
    equal(lines, ['Encryption: ' + text for text in (
        'Enabled', 'Disabled', 'Unknown', 'odd', 'Not in the results')], 'a switch')
    lines = page.evaluate('linesWith', [SNAPSHOTS, names, 'public', 'public:', [None, False]])
    equal(lines[:2], ['public: Not read', 'public: false'], 'a field that is null if nobody could read it')
    lines = page.evaluate('linesWith', [SNAPSHOTS, names, 'volume_id', 'Volume:', ['vol-gone', None]])
    equal(lines[:2], ['Volume: vol-gone', 'Volume: None'], 'a volume that is not in the report')
    names = example(results, TOPICS)
    for field, label, shown in (('DeliveryPolicy', 'Delivery Policy', False),
                                ('EffectiveDeliveryPolicy', 'Effective Delivery Policy', True)):
        lines = page.evaluate('linesWith', [TOPICS, names, field, label, [None, {'http': 1}]])
        equal([line is not None for line in lines], [shown, True, shown], f'the heading {label} without a document')


def hostile_values(page):
    """Names, tags, policies and names of fields are only ever text."""
    page.evaluate("""text => {
        const {sns, rds} = runResults.services, topics = sns.regions['eu-west-1'].topics, one = Object.values(topics)[0]
        Object.assign(one, {name: text, DisplayName: text, tags: {[text]: text}, [text]: [text], __proto__: null})
        Object.assign(one.Policy, {[text]: text})
        one.subscriptions.protocol = {[text]: [{Endpoint: text, arn: 'javascript:window.__scoutXss = 1'}]}
        topics[text] = structuredClone(one)
        sns.regions[text] = {topics: {[text]: one}}
        Object.values(Object.values(rds.regions['eu-west-1'].vpcs)[0].subnet_groups)[0][text] = {[text]: text}
    }""", HOSTILE)
    for path in (TOPICS, SUBNETS):
        text_of(page, path)
        page.evaluate("document.querySelectorAll('#report-page details').forEach(part => { part.open = true })")
        page.wait_for_timeout(100)
        check(HOSTILE in page.locator('#report-page').inner_text(), f'{path}: the value is missing')
        equal(page.evaluate("""[typeof window.__scoutXss, document.querySelectorAll('#report-page :is(img, script)').length,
            [...document.querySelectorAll('#report-page a')].filter(a => !a.getAttribute('href').startsWith('#')).length]"""),
              ['undefined', 0, 0], path)
    text_of(page, TOPICS)
    for number, expected in ((0, 1), (-1, 1)):  # A name in the first Region, and the only topic of a Region with such a name.
        page.locator('#report-page nav a', has_text=HOSTILE).nth(number).click()
        page.wait_for_function("number => document.querySelectorAll('#report-page article').length === number", arg=expected)
        check(HOSTILE in page.locator('#report-page article').inner_text(), 'the address of a hostile name')


def not_read(page):
    """What AWS did not let the scan read never looks like an answer."""
    queues, topics = text_of(page, QUEUES), text_of(page, TOPICS)
    for line in ('KMS master key id', 'SQS-managed encryption keys', 'Created on'):
        check(f'{line}: Not read' in queues and f'{line}: None' not in queues, queues[:600])
    for line in ('Access Control Policy Not read', 'Display name: Not read', 'Encrypted: Not read', 'Subscriptions Not read'):
        check(line in topics, topics[:600])
    empty = '''issues => { Object.assign(runResults.collection_status, {issues})
        runResults.services.sqs.regions = {'eu-west-1': {queues: {}}, 'us-east-1': {queues: {}}} }'''
    gap = {'scope': 'sqs', 'reason_code': 'AccessDenied'}
    for issue, notes in ((gap, 3), ({**gap, 'region': 'us-east-1'}, 2), ({**gap, 'reason_code': 'RuleEvidenceUnknown'}, 0),
                         ({**gap, 'scope': 'sns'}, 0)):
        page.evaluate(empty, [issue])
        equal(text_of(page, QUEUES).count('Not read completely'), notes, f'an empty list and the gap {issue}')
