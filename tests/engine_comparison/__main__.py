"""Numbers and differences of all providers, or of the named ones. --wrong-types: also values that no collector gives.

--record writes the list again: known differences keep their reason, new ones get none, and the gate refuses them until a
person has given them one.
"""
import argparse
import collections
import sys

import conftest  # noqa: F401  Its offline guard forbids the network and credentials.
from tests.engine_comparison.differences import kind_of
from tests.engine_comparison.everything import compare_provider
from tests.engine_comparison.listed import NO_REASON, problems, read_list, write_list
from tests.engine_comparison.rule_files import PROVIDERS


def _print_numbers(provider, result):
    alike, (conditions, still_open) = result.decided_alike(), result.open_conditions()
    print(f'{provider}: {len(set(result.rules.files))} rule files, {len(result.rules.names)} with their arguments; '
          f'{len(alike)} decided alike in both directions; {result.cases} cases, {result.rulesets} rulesets; '
          f'{conditions} conditions, {len(still_open)} not both met and not met; {len(result.differences)} differences')
    for name in result.rules.names:
        if name not in alike:
            print(f'  not decided alike in both directions: {name}, only {sorted(result.agreed[name]) or "nothing"}')
    for kind, number in sorted(collections.Counter(map(kind_of, result.differences)).items()):
        print(f'  {number} times {kind}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('providers', nargs='*', choices=[[], *PROVIDERS])
    parser.add_argument('--wrong-types', action='store_true')
    parser.add_argument('--record', action='store_true')
    chosen = parser.parse_args()
    found, wrong = {}, 0
    for provider in chosen.providers or PROVIDERS:
        result = compare_provider(provider, chosen.wrong_types)
        found[provider] = result.differences
        _print_numbers(provider, result)
        wrong += 0 if chosen.record or chosen.wrong_types else len([*map(print, problems(provider, result.differences))])
    if chosen.record:
        known = read_list()
        others = [provider for provider in PROVIDERS if provider not in found]
        kept = {provider: [one for where, one in known if where == provider] for provider in others}
        write_list({**kept, **found}, lambda one: known.get(one, NO_REASON))
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
