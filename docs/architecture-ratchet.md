# Architecture ratchet

New code keeps the limits of [AGENTS.md](../AGENTS.md), section "Code quality and architecture ratchet". Old code that is above a limit may stay, but must not get worse.

```
python tools/architecture_ratchet.py          # check, changes nothing
python tools/architecture_ratchet.py update   # after an improvement: write the lower values
python tools/architecture_ratchet.py list     # violations, exceptions, files that are not measured
```

It needs Git and `mccabe`, which comes with flake8. The lint gate of the offline CI runs the check in every job, together with a comparison of the baseline with the one of the
previous commit on `main` (for a pull request: of its target).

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

Only Python has metrics for functions and classes. For JavaScript they are [ticket 73](../.scratch/pci-01r/issues/73-ratchet-javascript.md). Fixtures in `tests/data` and files that
[AGENTS.md](../AGENTS.md) excludes from reading are not measured; `list` counts them. The third-party libraries of the report are in an archive.

## When the check fails

| Message | Meaning |
|---|---|
| `61, allowed 60` | The code is worse than the baseline, or new and above the limit. Change the code |
| `better than the baseline` | Run `update` and commit the baseline with the change, so that repaid debt does not return |
| `the baseline was raised` | Somebody edited the baseline. It only goes down |
| `The baseline was made for other limits` | A limit was changed. That is a decision of the owner and needs a new baseline in a change of its own |

Code that only moved keeps its allowance: files that Git recognizes as renamed, and functions or classes whose text is the same at another place or under another name. A copy gets no
allowance.

## Inherited lines

`tools/ratchet/inherited_lines.json` holds, for each phase of the [PCI roadmap](pci/PCI-01/PCI-01-ROADMAP.md), how many lines of today's production files come from the audited upstream revision. The
numbers only go down. They show progress and do not prove independence.

```
python tools/pci_inherited_lines.py           # check the files that changed since HEAD
python tools/pci_inherited_lines.py update    # after a deletion: write the lower numbers
python tools/pci_inherited_lines.py full      # count everything, at the end of a phase or after a change of the counting rules
```

`allowed` means that inherited lines came back, for example with a restored or copied file. `Run "update"` means that there are fewer now; commit the new numbers with the change. New lines of
a repair do not count. The counting rules are those of `tools/pci_provenance.py`. A clone needs the audited revision; every full clone has it.

## Exceptions

`tools/ratchet/exceptions.json` is a list. Every entry needs `path`, `symbol` (empty for the file), `metric`, `value`, `reason`, `alternatives`, `approval` (who and when), `ticket` (a file
in `.scratch`) and `expires` (a date). An expired, incomplete or unnecessary entry fails the check. Only the owner approves one. There is none today.
