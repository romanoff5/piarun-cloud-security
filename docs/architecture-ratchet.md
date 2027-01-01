# Architecture ratchet

New code keeps the limits of [AGENTS.md](../AGENTS.md), section "Code quality and architecture ratchet". Old code that is above a limit may stay, but must not get worse.

```
python tools/architecture_ratchet.py          # check, changes nothing
python tools/architecture_ratchet.py update   # after an improvement: write the lower values
python tools/architecture_ratchet.py list     # violations, exceptions, files that are not measured
```

It needs Git, `mccabe`, which comes with flake8, and `tree-sitter` with `tree-sitter-javascript`; the versions are in `tests/requirements-offline.txt`. The lint gate of the offline CI runs the check in every job, together with a comparison of the baseline with the one of an
earlier commit.

### The commit that the CI compares with

`offline.yml` sets `RATCHET_BASE` for this check and for the [inherited lines](#inherited-lines):

| Run | Compared with |
|---|---|
| Push to `main` | The commit that `main` had before the push |
| Pull request | The newest commit of its target |
| Started by hand for a branch | The commit where the branch left `main` (merge base), so every commit of the branch counts. Since [ticket 131](../.scratch/pci-01r/issues/131-base-of-a-run-by-hand.md); before, the parent commit only |
| Started by hand for `main`, or for a branch without a commit of its own | The parent commit, and the run says so in a notice |

**A run of `main` by hand does not replace the run of the push.** It does not find a violation that is older than the last commit. To check a push again, use "Re-run" on its run: it keeps the
commit from before the push. A comparison with the merge base is not possible there, because that is the commit itself and the check would always pass.

## What is measured

| Metric | Limit | Definition | Example |
|---|---:|---|---|
| `file_lines` | 200 | Physical lines with comments and blank lines, also a last one without a line break. Python, JavaScript, TypeScript, CSS, HTML, PowerShell, shell | A file `a`, line break, `b` has 2 |
| `function_lines` | 50 | From `def` to the last line. Decorators do not count | `def f():` and `pass` have 2 |
| `class_lines` | 150 | From `class` to the last line, with all methods | |
| `cyclomatic` | 10 | The value of `mccabe`: 1, and 1 for each `if`, `elif`, loop, `except` and loop `else`. `and`, `or`, `assert`, comprehensions and `match` do not count | A function with one `if` has 2 |
| `cognitive` | 15 | 1 for each `if`, `elif`, `else`, loop, `except`, `match`, conditional expression and group of equal `and` or `or`. All but `elif`, `else` and the groups cost 1 more for each level they are nested in. Recursion does not count | A loop with an `if` in it has 1 + 2 = 3 |
| `nesting` | 4 | Deepest level of `if`, loops, `try`, `with` and `match`. `elif` stays on its level. An inner function starts again | An `if` in a loop has 2 |
| `parameters` | 5 | Named parameters without `self` and `cls`. `*args` and `**kwargs` do not count | `def f(self, a, *, b)` has 2 |

### JavaScript

`.js`, `.mjs` and `.cjs` have the same metrics and limits since [ticket 73](../.scratch/pci-01r/issues/73-ratchet-javascript.md). What differs from Python:

| Metric | Definition for JavaScript | Example |
|---|---|---|
| `function_lines` | Every function counts: declaration, expression, arrow, method, getter, generator. From its first word to the closing bracket | `x => {`, `return x`, `}` have 3 |
| `cyclomatic` | 1, and 1 for each `if`, loop, `catch` and `case`. `default`, `&&`, `\|\|`, `??` and `? :` do not count. An inner function counts for itself only | A `switch` with two `case` and `default` has 3 |
| `cognitive` | As for Python. `catch`, `switch` and `? :` stand for `except`, `match` and the conditional expression; `??` counts like `&&` | A loop with an `if` in it has 1 + 2 = 3 |
| `nesting` | Levels of `if`, loops, `try`, `switch` and `with`. `else if` stays on its level | |
| `parameters` | A destructured parameter counts as one, `...rest` does not count | `(a, {b, c}, ...d)` has 2 |

- A function without a name has the one of its place: `a.b = function` is `a.b`, a callback in `$(x).on(…)` is `on()`, any other is `anonymous`. The same name again gets a number.
- A function around a whole file counts like any other, so it cannot be longer than 50 lines. A new file does not need one if it is a module.
- A file with a syntax error stops the check. The parser would go on and leave out what it did not understand.
- **Not measured:** TypeScript, and scripts inside HTML files. Both have the length of the file only. Check their functions by hand, or keep scripts out of HTML.
- The baseline names the languages that it covers. A new language brings in the violations that were in the code of the commit before it, and nothing that is worse or new.

### What is left out

Other files than Python and JavaScript have a length only. Fixtures in `tests/data` and files that
[AGENTS.md](../AGENTS.md) excludes from reading are not measured; `list` counts them. The third-party libraries of the report are in an archive.

## When the check fails

| Message | Meaning |
|---|---|
| `61, allowed 60` | The code is worse than the baseline, or new and above the limit. Change the code |
| `better than the baseline` | Run `update` and commit the baseline with the change, so that repaid debt does not return |
| `The baseline does not cover` | A language is measured now that the baseline does not know. Run `update` |
| `the baseline was raised` | Somebody edited the baseline. It only goes down |
| `The baseline was made for other limits` | A limit was changed. That is a decision of the owner and needs a new baseline in a change of its own |

Code that only moved keeps its allowance: files that Git recognizes as renamed, and functions or classes whose text is the same at another place or under another name. A copy gets no
allowance.

## Inherited lines

`tools/ratchet/inherited_lines.json` holds, for each phase of the [PCI roadmap](pci/PCI-01/PCI-01-ROADMAP.md), how many lines of production files come from the audited upstream revision. The numbers
only go down. **They are an engineering indicator of the migration. They prove neither independence nor anything about a licence.**

```
python tools/pci_inherited_lines.py           # check the files that changed since HEAD
python tools/pci_inherited_lines.py update    # write lower numbers
python tools/pci_inherited_lines.py full      # count every file
python tools/pci_inherited_lines.py compare   # count both ways and show differences
```

**How it counts.** A file that is an upstream file apart from its name or format counts whole. In every other file `git blame -w -M -C -C -C --no-follow` finds the lines that some upstream file
already had. The result depends on the file and on the upstream revision, and on no other file. So a check counts the files that changed and adds the difference to the recorded numbers. If the
counting rules themselves changed, it counts everything.

**Exception for `piarun`** (owner, 2026-12-26, E-55): a plain import line and the signature of `fetch_all` do not count there, because any AWS module has them. A copied file still counts whole. In `ScoutSuite` nothing
is left out, so the exception makes no number smaller.

**Exception for the AWS rule files** (owner, 2026-12-29 and 2026-12-31, decision D of E-68, E-89): in `piarun/providers/aws/rules`, lines that only the rule format gives do not count: brackets, fields, paths, operators, numbers and single
values, the name of a dashboard and of the product Oracle DB. An address of the AWS documentation does not count either, but `tools/pci_rule_texts.py` wants a reason for each file that shares one. Texts and
other addresses count, and a copied file still counts whole. The files moved there in ticket 38, and the number fell by 5,681 with it. That is **no replaced code**: this exception leaves out 2,747 lines, and Git does not follow the other short lines to another folder. Compared line by line with every upstream rule file, only format, addresses of AWS, names of dashboards and the product name are the same.

**What the record holds**

| Field | Rule |
|---|---|
| `audited` | Numbers of the audited commit. Never change |
| `adjustments` | Changes of the counting rules, with size, reason, ticket and approval. The size must be exactly what the new rules change. **An adjustment is no replaced code** |
| `rollbacks` | Approved returns of inherited code, for example when a replacement is reverted. Allow exactly their lines, once |
| `rules` | Digest of the files that decide what is counted |
| `not_counted` | Production files without countable lines, each with a reason |
| `lines` | Numbers now, by phase. `piarun` stays at 0 |

Earlier entries of the two lists cannot be changed. A new folder at the top must be declared as production or not in `tools/ratchet/inherited.py`.

| Message | What to do |
|---|---|
| `allowed` | Inherited lines came back. Remove them, or ask the owner for an entry in `rollbacks` |
| `Run "update"` | There are fewer lines or other rules. Commit the new record with the change |
| `adjustments name` | The counting rules change a number. Name it in `adjustments`, with the approval of the owner |
| `not named in the record` | A production file got a name or ending that is not counted |

Run `update` before each commit that removes inherited lines, and `check --base origin/main` before a push: the CI compares with [an earlier commit](#the-commit-that-the-ci-compares-with) of `main`, and a check against `HEAD` cannot see that an earlier commit missed its update.

A clone needs the audited revision; every full clone has it. In a shallow one, fetch it as `offline.yml` does.

The CI runs it in the Linux job, in less than 15 seconds for up to about 280 modified files ([times](pci/PCI-03/VERIFICATION.md#time)).

**Limit:** a person who changes the check, its tests and the record in one commit can still weaken it. This shows in the diff; the check protects against accidents.

**Evidence.** `tools/pci_negative_checks.py` breaks each rule of all four PCI gates, and `tools/pci_line_scenarios.py` compares the short with the full count for each kind of change. Both work in
a disposable clone. Start them on GitHub with the workflow "Targeted checks".

## Exceptions

`tools/ratchet/exceptions.json` is a list. Every entry needs `path`, `symbol` (empty for the file), `metric`, `value`, `reason`, `alternatives`, `approval` (who and when), `ticket` (a file
in `.scratch`) and `expires` (a date). An expired, incomplete or unnecessary entry fails the check. Only the owner approves one. There is none today.
