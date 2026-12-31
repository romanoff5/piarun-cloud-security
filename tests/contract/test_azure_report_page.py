"""The page of an Azure report: complete evidence as text, no script, and nothing that a browser would fetch."""
import base64
import hashlib
from html.parser import HTMLParser
import re

import pytest

from piarun.engine import path_of
from piarun.report.azure import AzurePage
from piarun.report.azure.markup import link, text
from piarun.scan.azure.exceptions import with_exceptions
from tests.contract.azure_bridge_harness import FIRST, SECOND
from tests.contract.azure_report_cases import BROAD, HOSTILE, HTTPS, REFUSED, SECRET, assessed, finding, report_of
from tests.contract.report_suite import report_problems


VOID = ('meta', 'br', 'img', 'link', 'input', 'hr')


class Page(HTMLParser):
    """Elements, attributes and shown text, as a browser would see them."""

    def __init__(self, source):
        super().__init__()
        self.elements, self.attributes, self.shown, self.open = [], [], [], []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.elements.append(tag)
        self.attributes += [(tag, name, value) for name, value in attrs]
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        assert self.open.pop() == tag

    def handle_data(self, data):
        self.shown.append(data)

    @property
    def text(self):
        return ''.join(self.shown)


@pytest.fixture(scope='module')
def report():
    found = report_of(assessed())
    chosen = path_of(finding(found, BROAD).flagged[0])
    return with_exceptions(found, {'network': {BROAD: [chosen]}, 'aad': {'earlier-rule': [HOSTILE]}})


@pytest.fixture(scope='module')
def source(report):
    return AzurePage('synthetic', report.details).render(report.results)


@pytest.fixture(scope='module')
def page(source):
    return Page(source)


def test_it_keeps_the_promises_of_every_report():
    assert report_problems(AzurePage()) == []


def test_every_open_item_is_shown_with_its_identifier_and_evidence(report, page):
    for one in report.results.findings:
        assert one.rule_id in page.text and one.text.title in page.text
        for item in (*one.flagged, *one.excepted):
            assert item.resource.id in page.text
    for value in (FIRST, SECOND, REFUSED, 'owner@example.com', '8.8.0.0/24', '"supportsHttpsTrafficOnly": false', 'one.two',
                  'Tags: note=', '/firewallRules/all', 'Tags: owner=network-owner@example.com',
                  'Tags: owner=storage-owner@example.com'):
        assert value in page.text


def test_gaps_name_their_subscription_reason_and_read(report, page):
    for scope in report.details.scopes:
        for gap in scope.gaps:
            assert gap.reason in page.text and (gap.operation or '') in page.text
    assert 'This assessment is incomplete.' in page.text and 'could not be verified' in page.text


def test_an_exception_that_accepts_nothing_is_shown_as_not_applied(page):
    assert 'not applied: rule_without_verified_equivalent' in page.text
    assert 'Accepted by an exception, still insecure (1)' in page.text


def test_hostile_text_stays_text(source, page):
    assert '<img src=x onerror="document.title=1">&[U+202E]</script>' in page.text
    assert not {'script', 'img', 'iframe', 'object', 'embed', 'form', 'link', 'base', 'svg'} & set(page.elements)
    assert not [name for _, name, _ in page.attributes if name.startswith('on') or name in ('style', 'src', 'srcset')]
    assert page.open == [] and '\u202e' not in source


def test_nothing_is_fetched_and_only_the_style_of_the_page_is_allowed(source, page):
    policy, = (value for tag, _, value in page.attributes if tag == 'meta' and value and value.startswith('default-src'))
    style, = re.findall('<style>(.*?)</style>', source, re.DOTALL)
    digest = base64.b64encode(hashlib.sha256(style.encode()).digest()).decode()
    assert policy == f"default-src 'none'; style-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'"
    assert 'url(' not in style and '@import' not in style
    links = {value for tag, name, value in page.attributes if tag == 'a' and name == 'href'}
    assert all(value.startswith(('#', 'https://learn.microsoft.com/', 'https://github.com/Azure/')) for value in links)
    assert {value for tag, name, value in page.attributes if tag == 'a' and name == 'rel'} == {'noreferrer noopener'}


def test_every_link_inside_the_page_has_a_target(page):
    targets = {value for _, name, value in page.attributes if name == 'id'}
    assert {value[1:] for _, name, value in page.attributes if name == 'href' and value.startswith('#')} <= targets


def test_no_planted_secret_reaches_the_page(source):
    assert SECRET not in source and 'synthetic-value' not in source


@pytest.mark.parametrize('address', [
    'javascript:alert(1)', 'http://example.com/', 'https://', 'https://a@example.com/', 'https://[', '//example.com',
    'data:text/html,x', 'https://example.com/\u202e'])
def test_another_address_than_plain_https_is_no_link(address):
    assert not link(address).startswith('<a')


def test_an_attribute_cannot_be_left():
    assert text('"><b>') == '&quot;&gt;&lt;b&gt;'
    assert link('https://example.com/"onclick="x').count('"') == 4


def test_a_failed_write_keeps_the_earlier_page(tmp_path, report, monkeypatch):
    earlier = tmp_path / 'synthetic.html'
    earlier.write_text('earlier', encoding='utf-8')
    monkeypatch.setattr('piarun.report.azure.page._write', lambda *_: (_ for _ in ()).throw(OSError('full')))
    with pytest.raises(OSError, match='full'):
        AzurePage('synthetic', report.details).write(report.results, tmp_path)
    assert [(path.name, path.read_text(encoding='utf-8')) for path in tmp_path.iterdir()] == [('synthetic.html', 'earlier')]


def test_a_secure_and_complete_result_says_so_without_a_warning():
    from tests.contract.report_suite import SAMPLES
    shown = Page(AzurePage().render(SAMPLES['secure'])).text
    assert 'Everything that was selected could be read.' in shown and 'incomplete. ' not in shown
    assert HTTPS not in shown
