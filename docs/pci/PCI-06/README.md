# The new AWS rules: list, guide and checks

- [List of the rules](RULE-LIST.md) with requirement, source and level, and the approved changes of levels, L1 to L8.
- [Guide](WRITING-GUIDE.md) for whoever writes texts and conditions.

# Checks

Two tools of [ticket 107](../../../.scratch/pci-01r/issues/107-rule-reference.md) check every change of the AWS rules in PCI-06 ([plan](../../../.scratch/pci-06/spec.md)). Both run in the Linux job of the CI.

```
python tools/compare_rules.py                    # does a rule say something else than at c1112d05d?
python tools/compare_rules.py --without-accounts # faster, made-up data only; lists differences and checks no approval
python tools/pci_rule_texts.py                   # does a text or a condition still equal the original project?
```

**`--details` is for the checker only.** It prints former values and equal words. Whoever writes the texts gets the name of the rule and the kind of the difference.

## Comparison of outcomes

The same engine judges the same data with two versions of the rule files. Compared are:

- **what is written:** rule IDs, item names, arguments, levels, evidence, mappings, and every entry of every ruleset. Titles, reasons, remediations and references may change;
- **what comes out:** the outcome of every item, the finding in the report, and what the exceptions that a user saved for the former finding hide now.

The data is made up from the conditions of both versions, so a new branch in either of them gets a case. The synthetic accounts are added for each rule that changed. A rule that did not change is not judged.

| Kind | Meaning |
|---|---|
| `insecure is lost`, `insecure becomes unknown`, `unknown looks clean` | A user loses a warning. Needs a decision of the owner, never only a reason |
| `newly insecure`, `newly unknown`, `other item` | A report shows more or something else |
| `finding`, `exception` | Same items, but another field of the finding, or a saved exception acts differently |
| `setting`, `ruleset`, `rule is gone`, `rule is new` | The files say something else |

An approved difference is an entry in `tests/data/rule-differences.json`. `--entries` prints it without its reason and decision. It holds the digest of the differences, so one that comes later is not covered. An entry that nothing needs is a problem.

**Limits.** For one rule no made-up data shows an insecure answer, because it needs a list of networks of the user: `ec2-security-group-whitelists-non-elastic-ips`. The [contract tests](../../../tests/contract/optional_cases/network.py) show it. The tool names a further one. An equal answer for made-up data is no proof for every configuration.

**Time:** 10 to 12 seconds without a changed rule, about 2 minutes if all 147 inherited rules have changed, measured on the owner's computer.

## Before a push of new rule files

A new rule file changes three records. Each is renewed only after the difference was looked at and explained:

1. `python tools/pci_inherited_lines.py update --base origin/main`, and `check` with the same base. **Not against `HEAD`:** an earlier commit that missed its update is not noticed there.
2. `python -B -m tests.default_output FOLDER` for both commits, then a diff. Titles of rules and filters are in the report. `--record` writes the new values.
3. `python -B -m tests.evidence_record FOLDER`, the same way. The made-up data comes from the conditions, so other conditions give other data. To show that the evidence itself is the same, let the new rules judge the old data.

## Copied texts and conditions

Titles, reasons and remediations are compared with the rules of all providers of the original project. An equal sentence of three words or more counts, and so do six equal words in a row. A name of several words counts as one word.

`inherited-rules.json` names the files that are still too close: none with texts since ticket 38, and 89 with conditions on 2026-12-31, all of them inherited or, with a reason, asked in the only possible way. No own rule file has a hit, and none can be put on the list. Conditions count as equal also in another order or with another form of the paths. A ticket that writes a file anew removes its entry. A condition that stays equal, because a fact can be asked in one way only, keeps its entry with the reason.

It also lists, with a reason, each file with an address of the AWS documentation that an upstream rule has too: 56 files (owner, 2026-12-31, E-89). A page about a fact has only one address. Own files are listed here as well. A new shared address fails the check until it has a reason.

**Limit:** passing proves nothing by itself. A title of fewer than six words can be close without a hit: compare the words of short titles, too. A text that says the same in other words is for the review.
