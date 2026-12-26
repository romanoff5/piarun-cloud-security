"""What the evidence of AWS rules says about synthetic data, with each engine: one digest for each rule.

`tests/data/evidence.json` holds the values from before ticket 96 moved the walk through the resources. They describe the output
of that day and say nothing about whether it is right; the rule cases in tests/contract do that. When a change is intended:

    python -B -m tests.evidence_record FOLDER     # write what the digests are made of; compare two commits with a diff tool
    python -B -m tests.evidence_record --record   # write new values and name the reason in the commit
"""
import collections
import functools
import json
from pathlib import Path
import sys
from unittest.mock import patch

from piarun.rules.rulesets import Ruleset as NewRuleset
from ScoutSuite.bridge import run as bridge
from ScoutSuite.core.processingengine import ProcessingEngine
from ScoutSuite.core.run_context import RunContext
from tests.default_output import _masked, digest
from tests.engine_comparison.accounts import SCANS, collected, variants
from tests.engine_comparison.generated import cases_of, together
from tests.engine_comparison.judging import _provider, quietly
from tests.engine_comparison.rule_files import all_rules


RECORD = Path(__file__).parent / 'data/evidence.json'
OUTCOMES = ('secure', 'insecure', 'unknown', 'not_applicable')
ENGINES = ('inherited', 'piarun')


def judged(engine, rules, services, issues=()):
    """(the provider with its findings, the context with gaps and checked paths) after one evaluation."""
    provider, context = _provider(rules.provider, services, issues), RunContext(provider=rules.provider)
    context.collection_issues += [dict(issue) for issue in issues]
    with quietly(), patch('ScoutSuite.core.run_context.get_current_run_context', lambda: context), \
            patch('ScoutSuite.core.rule_evidence.get_current_run_context', lambda: context), \
            patch('ScoutSuite.core.processingengine.get_current_run_context', lambda: context), \
            patch('ScoutSuite.core.undetermined.get_current_run_context', lambda: context):
        if engine == 'inherited':
            ProcessingEngine(rules.old).run(provider)
        else:
            with patch.object(bridge, 'read_ruleset', lambda *_: NewRuleset('', rules.new)):
                bridge.evaluate(provider, context, rules.old, [], [])
    return provider, context


def text_of(engine, rules, services, issues=()):
    """{rule: its finding as text}, and under "context" the gaps and the number of checked paths."""
    provider, context = judged(engine, rules, services, issues)
    found = {name: finding for data in provider.services.values() for name, finding in (data.get('findings') or {}).items()}
    seen = sorted((*place, sorted(counts.items())) for place, counts in context.aws_telemetry_snapshot()['evidence'].items())
    found['context'] = {'gaps': context.collection_issues, 'checked': seen}
    return {name: _masked(json.dumps(finding, ensure_ascii=False, default=str)) for name, finding in found.items()}


@functools.cache
def rules_with_evidence():
    """{rule: Rules with this one alone}"""
    rules = all_rules('aws')
    old = [rule for chosen in rules.old.rules.values() for rule in chosen]
    return {name: rules.only(position) for position, name in enumerate(rules.names)
            if getattr(old[position], 'evidence_policy', None)}


@functools.cache
def made_services():
    """{rule: {case: services}} in which each condition of the rule is met and not met, also without its value and with null
    instead. Rules that include the same long file share its questions, so the order of the rules decides who asks them."""
    tried = set()
    return {name: together(one.new[0], cases_of(one.new[0], tried)) for name, one in rules_with_evidence().items()}


def of_rule(name):
    one = rules_with_evidence()[name]
    return {f'{case}, {engine}, {part}': text for case, services in made_services()[name].items() for engine in ENGINES
            for part, text in text_of(engine, one, services).items()}


def _chosen_variants(account, services):
    """An account where everything is wrong has most evidence. For the others the order of the data is enough."""
    found = variants(services)
    return found if account.endswith('-bad') else {'turned order': found['turned order']}


def of_account(account):
    """{rule: {variant and engine: text}} of one synthetic scan. An ID that two entries have is left out."""
    services, issues = collected('aws', account)
    issues.sort(key=lambda issue: json.dumps(issue, sort_keys=True))  # Services are read at the same time.
    rules, found = all_rules('aws'), collections.defaultdict(dict)
    here = rules.only(*(position for position, name in enumerate(rules.names)
                        if not name.endswith(')') and rules.new[position].service in services))
    for variant, data in _chosen_variants(account, services).items():
        for engine in ENGINES:
            for name, text in text_of(engine, here, data, issues).items():
                found[name][f'{variant}, {engine}'] = text
    return found


def counts_of(texts):
    """How often the evidence gave each outcome, so that a record of empty evidence is noticed."""
    counts = collections.Counter()
    for text in texts:
        found = json.loads(text)
        counts.update((found.get('evaluation_summary') or {}).get('counts', {}) if isinstance(found, dict) else {})
    return [counts[outcome] for outcome in OUTCOMES]


def summary_of(texts):
    """[digest, number of each outcome]"""
    return [digest('\n'.join(f'{name}: {texts[name]}' for name in sorted(texts))), *counts_of(texts.values())]


def _write(folder):
    folder.mkdir(parents=True, exist_ok=True)
    everything = {name: of_rule(name) for name in rules_with_evidence()}
    everything.update({f'{account} {name}': texts for account in SCANS['aws'] for name, texts in of_account(account).items()})
    for name, texts in everything.items():
        lines = [f'{part}: {text}' for part, text in sorted(texts.items())]
        (folder / f'{name}.txt').write_text('\n'.join(lines), encoding='utf-8')


def _record():
    found = {'rules': {name: summary_of(of_rule(name)) for name in rules_with_evidence()},
             'accounts': {account: {name: summary_of(texts) for name, texts in sorted(of_account(account).items())}
                          for account in SCANS['aws']}}
    text = json.dumps(found, separators=(',', ':')).replace('],', '],\n').replace('{', '{\n')
    RECORD.write_text(text + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    import conftest  # noqa: F401  Its offline guard forbids the network and credentials.
    _record() if sys.argv[1:] == ['--record'] else _write(Path(sys.argv[1]))
