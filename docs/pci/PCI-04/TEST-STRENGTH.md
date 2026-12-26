# Strength of the tests that replace inherited ones

Tickets [100](../../../.scratch/pci-01r/issues/100-remove-the-old-evaluation.md) and [101](../../../.scratch/pci-01r/issues/101-remove-the-old-rule-loading.md), by the
[method of PCI-02](../PCI-02/TEST-RETIREMENT.md). `tools/compare_test_strength.py` puts one fault at a time into a module of the inherited engine and asks both sets of tests. Exit code 0: no fault is noticed by the inherited tests alone.

Measured on GitHub on 2026-12-26 at commit `4103175ce`, the last one with both engines:

| Module | Inherited tests | Tests that stay | Faults | Noticed by the inherited | By the others | By neither | Only by the inherited | Run |
|---|---|---|---:|---:|---:|---:|---:|---|
| `core/conditions.py` | `test_utils_conditions.py` | `contract/test_rule_format.py`, `test_pci02a_missing_values.py`, `test_pci02a_network_ranges.py` | 202 | 134 | 190 | 12 | **0** | [51931198419](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51931198419) |
| `core/condition_values.py` | `test_utils_conditions.py` | the same | 16 | 8 | 11 | 5 | **0** | [51931204429](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51931204429) |
| `core/utils.py` | `test_rules_processingengine.py` | `contract/test_rule_format.py` | 14 | 13 | 14 | 0 | **0** | [51931201152](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51931201152) |

In that commit `test_rule_format.py` asked the inherited engine about each case of `operator_cases.py` and `rule_file_cases.py`. `contract/test_operators.py` and `contract/test_declared_rules.py` ask `piarun` about the same cases, so what the
measurement proved about the cases holds for the new engine.

The method covers functions only. What replaces the tests of classes:

| Gone | Tested now by |
|---|---|
| `test_rules_ruleset.py` (`Ruleset`, `Rule`, `RuleDefinition`) | `tests/test_rulesets.py`: names with and without ending, own files, the question about the environment, missing and malformed files, a missing rule, profiles. `contract/test_rule_reading.py`: everything inside of a ruleset |
| `test_engine_comparison.py` and its list of differences | Nothing: there is one engine. The approved differences are in [ENGINE-DIFFERENCES.md](ENGINE-DIFFERENCES.md) |
| `test_engine_option.py` | `tests/test_scans_with_rules.py`: everything that still exists without the option |

`test_rules_processingengine.py` and its 43 fixtures stay: they are recorded AWS cases, and the new engine passes them unchanged.

## Changed expectations

Our own tests of the inherited engine now ask the new one. These answers changed, each by an approved [difference](ENGINE-DIFFERENCES.md#reasons-by-risk):

| Test | Before | Now | Reason |
|---|---|---|---|
| `test_pci02a_missing_values.py`: `empty` without a value | Not met | Unknown | DIFF-16 |
| The same: `portsInPortList` with the number 7 | Unknown | Not met; a text that is no port is unknown | X-29 |
| `test_pci02a_network_ranges.py`: one of the known ranges cannot be read | Met or not met by the others | Unknown | DIFF-17 |
| `test_pci02a_public_statements.py`: `aws:SourceIp` is no range | Everyone | Unknown | DIFF-17 |
| `test_pci02a_split_ranges_inherited.py`: a range beside one without a value | Not met | Unknown | DIFF-17 |
| `test_p6h_collection_gaps.py`, `test_m04_completeness.py`: nothing collected at the path of the rule | Not applicable | Incomplete | DIFF-14 |
| `test_rule_status_propagation.py`: the evidence of a rule cannot be read | No items | Incomplete, and the items stay | See [below the repairs](ENGINE-DIFFERENCES.md#faults-of-the-new-side) |
| The same: a gap with a name that is no service | Without influence | Concerns every service | [Ticket 94](../../../.scratch/pci-01r/issues/94-bridge-and-package.md) |
