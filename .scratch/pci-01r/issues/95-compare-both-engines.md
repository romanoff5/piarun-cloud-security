# 95 — Compare both engines

Status: done
Phase: PCI-04. Size: M. Blocked by: [94](94-bridge-and-package.md). Session: any.
Approval: the owner started PCI-04 on 2026-12-26 (E-38). Plan: [PCI-04](../../pci-04/spec.md).
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

Every difference between the engines is known, and repaired or approved.

## Scope

- A tool that lets both engines judge the same collected data and compares the results in the [canonical form](04-canonical-comparison.md).
- All 769 rule files of the seven providers, with synthetic data: careful, everything wrong, without access, missing values, turned order.
- For rules without a rule case, data generated from the paths of the rule, so that each condition is met and not met at least once.
- A list of differences: rule, item, both outcomes, reason, source, decision.

## Tests

- A deliberate difference in each outcome is found.
- The number of rules that were really decided is reported; a rule without data is not a match.

## Acceptance

- No open difference. Fewer insecure items only with the approval of the owner.
- The comparison is a gate in CI until ticket 100.

## Inherited lines

None.

## Rollback

Revert the commit; the gate goes with it.

## Result (2026-12-26)

Built and tested. The 17 reasons for differences waited for the owner at this point; the decisions are below. The list by risk, with sources and recommendations: [differences](../../../docs/pci/PCI-04/ENGINE-DIFFERENCES.md).

- Tool, data and gate: `tests/engine_comparison/`, `tests/test_engine_comparison.py`; exact list: `tests/data/engine-differences.json`. The gate runs with the other tests in Offline CI until ticket 100 and adds about one minute.
- 769 rule files, 838 with their arguments, 21 rulesets, 15,393 cases. Both engines called the same item secure and the same item insecure for 795 of 838. Of the other 43, 38 have a listed difference, and 5 cannot be decided by any data here.
- 1,782 differences: 221 insecure to secure (all false alarms of today), 28 insecure to unknown, 10 unknown to secure, 42 newly insecure, 1,462 newly unknown, 19 other. On ordinary data only two show up: the root user (DIFF-11) and paths that were not collected (DIFF-14).
- Real findings get lost in one place: five Google Cloud firewall rules (DIFF-01). They become incomplete and never clean.
- Repaired against RULE-FORMAT.md: a principal of a wrong type was secure and is unknown; a strange name of a Region ended the scan with exit code 106. No rule file, ruleset or outcome was changed.
- Self-test: each wrong outcome of the new engine is noticed, in all six directions, and so is a fault that spoils the data. New [disagreements](../../../docs/pci/PCI-02/DISAGREEMENTS.md): X-36 to X-39.
- Not explained: the Google Cloud scan that once stopped without a visible error. About 300 repetitions ended normally, with stand-ins for parts of the Google libraries. `tests/engine_comparison/repeated_scans.py` repeats it on GitHub with the real ones; it has not run.
- Checks on Windows with Python 3.14: the gate for all providers (Google Cloud with stand-ins), tests of bridge gaps, public statements, ledger and boundaries; ratchet, boundaries, ledger, inherited lines (57,751), flake8.
  One test of the bridge (G-25) cannot run on this computer, because `pkg_resources` is missing. The Offline CI had not run at this point; its result is below.

## Decisions and repairs (2026-12-26)

The owner decided about all 17 reasons (E-44 to E-46), and **no difference is open**. The numbers above are those before the repairs; the [differences](../../../docs/pci/PCI-04/ENGINE-DIFFERENCES.md) have the new ones: 771 rule files, 802 of 840 decided alike in both directions, 1,741 differences.

- Approved: 11 reasons. Repaired: DIFF-01, 02, 08, 11, 12, 13, with tests for both engines first (`tests/test_repaired_rule_files.py`, `tests/test_repaired_dns_ruleset.py`).
- For scans without the option: DIFF-02 reports fewer network policies (false alarms), DIFF-13 adds eight entries to an optional Azure ruleset, and DIFF-12 two checks of DNSSEC keys to an optional Google Cloud ruleset. Rule IDs, items and exceptions of the others are the same.
- DIFF-12: this ticket first called two rule files of Google Cloud missing. They exist, and only their names in the ruleset lacked `.json`. The owner had approved to take the names out, which would have dropped two real checks, and decided again with the right description (E-46).
- The gate failed on Linux in the [first full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51915343142) for `bf0991005`: Windows and Linux sort the names of files differently, and the generated data depended on it. Repaired in the tool with a test (`d742461a3`); the product was not affected. The Offline CI for `2b9d671f4` passed on Linux and Windows. The data of all providers is also the same for five values of `PYTHONHASHSEED`. The cause does not explain the scan that once stopped: a scan reads rule files by name, and the order is always the same on one computer.
- 600 repeated scans with the new engine [passed on GitHub](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51915424873). The scan that once stopped is still not explained.
- The [full Offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/51919006359) for `2928beb17`, with all repairs, passed on Linux and Windows (6,564 tests each). Open and not part of this ticket: X-37 for three Aliyun rules and one Kubernetes rule, which are wrong in both engines in the same way.
