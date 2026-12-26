"""The product is Piarun Cloud Security; Scout Suite and NCC Group stay only as attribution or technical names.

NOTICE.md lists where the original names remain and why.
"""
import json
import re
from pathlib import Path

import ScoutSuite
from ScoutSuite.core.cli_parser import ScoutSuiteArgumentParser
from ScoutSuite.utils import get_user_agent

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'ScoutSuite/output/data'
UPSTREAM = re.compile(r'\bScout(?: ?Suite)?\b|NCC ?Group|nccgroup', re.IGNORECASE)
TECHNICAL = re.compile(r'scoutsuite[-_/][\w./-]+|scout-report', re.IGNORECASE)  # Files, folders and commands.
ATTRIBUTION = {'about_scoutsuite.html', 'report_footer.html'}


def _help_texts(parser):
    for action in parser._actions:
        yield str(action.help or '')
        for child in getattr(action, '_choices_actions', []):
            yield str(child.help or '')
        if isinstance(action.choices, dict):
            for child in action.choices.values():
                yield from _help_texts(child)
    for group in parser._action_groups:
        yield str(group.title or '')


def test_command_line_uses_the_product_name(capsys):
    parser = ScoutSuiteArgumentParser().parser
    leftovers = {text for text in _help_texts(parser) if UPSTREAM.search(TECHNICAL.sub('', text))}
    assert not leftovers
    try:
        parser.parse_args(['--version'])
    except SystemExit as stop:
        assert stop.code == 0
    assert capsys.readouterr().out.strip() == 'Piarun Cloud Security ' + ScoutSuite.__version__


def test_requests_identify_this_product_and_not_upstream():
    assert get_user_agent() == 'Piarun Cloud Security/%s (https://github.com/romanoff5/piarun-cloud-security)' % (
        ScoutSuite.__version__)
    for path in [path for package in ('ScoutSuite', 'piarun') for path in (ROOT / package).rglob('*.py')]:
        for line in path.read_text(encoding='utf-8').splitlines():
            if re.search(r'user.agent', line, re.IGNORECASE) and 'import' not in line:
                assert not UPSTREAM.search(line), '%s: %s' % (path.name, line.strip())


def test_report_shows_upstream_names_only_as_attribution():
    for path in (DATA / 'html').rglob('*.html'):
        if path.name in ATTRIBUTION:
            continue
        text = re.sub(r'<!--.*?-->|<script(?![^>]*handlebars)[^>]*>.*?</script>|<[^>]+>|\{\{.*?\}\}', ' ',
                      path.read_text(encoding='utf-8'), flags=re.DOTALL)
        assert not UPSTREAM.search(text), path.name


def test_rule_and_ruleset_texts_do_not_claim_upstream_endorsement():
    for path in (ROOT / 'ScoutSuite/providers').glob('*/rules/**/*.json'):
        if path.relative_to(ROOT / 'ScoutSuite/providers').parts[0] in ('azure', 'gcp'):
            continue  # Frozen by test_m07_deferred_provider_preservation.py until their own migration.
        document = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(document, dict):
            continue
        for field in ('about', 'description', 'rationale', 'remediation', 'owner'):
            assert not UPSTREAM.search(str(document.get(field) or '')), '%s: %s' % (path.name, field)


def test_required_attribution_stays():
    notice = (ROOT / 'NOTICE.md').read_text(encoding='utf-8')
    for text in ('modified version of [Scout Suite](https://github.com/nccgroup/ScoutSuite)', 'copyright NCC Group',
                 'GNU General Public License, version 2', '7909f2fc6186063e5c9e7ddef8c4d7d1072c8f3d', 'Modified since'):
        assert text in notice
    assert 'GNU GENERAL PUBLIC LICENSE' in (ROOT / 'LICENSE').read_text(encoding='utf-8')
    assert ScoutSuite.__author__ == 'NCC Group'
    assert 'authors = [{name = "NCC Group"}' in (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    assert 'Copyright of the original work remains with NCC Group' in ' '.join(readme.split())
    for name in ATTRIBUTION:
        text = ' '.join((DATA / 'html/partials' / name).read_text(encoding='utf-8').split())
        assert 'copyright NCC Group' in text and 'version 2' in text
