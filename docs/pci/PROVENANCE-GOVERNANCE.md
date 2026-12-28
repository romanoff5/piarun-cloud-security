# Minimum provenance governance

In force since 2026-12-25 (PCI-02, [ticket 01](../../.scratch/pci-01r/issues/01-provenance-governance.md)). It implements the
[programme charter](../../.scratch/pci-programme/spec.md), above all "Maintain evidence of design decisions, component provenance, sources", and the
[independence standard](PCI-01/PCI-01-ROADMAP.md#independence-standard). PCI-03 adds contracts and CI ratchets; they are not defined here.

## Ledger

Each new independent component has one file in [`ledger/`](ledger/). It is written **with** the component, not afterwards. `python -B tools/pci_ledger.py` checks it, and so does
`tests/contract/test_ledger.py` in every CI run.

| Field | Content |
|---|---|
| `component`, `ticket`, `date` | Short name, ticket file, date of the last change |
| `kind` | `component`: product code in `piarun/`. `contract-test`: knows no scanner module. `adapter`: connects such tests with one implementation. `regression-test`: tests a repair of today's product and may know its modules. `description`, `tool` |
| `files` | Paths or patterns. Each governed file belongs to exactly one entry |
| `sources` | List of `type`, `reference` and `used_for`; types below |
| `decisions` | Why it is built this way |
| `author` | Who is responsible, and which tool wrote it with which input |
| `exposure` | What the author or the session had read before: `none`, `observed-output`, `inherited-source`. With a sentence that says what |
| `reviewer` | Who examined it, or `pending` |
| `limits` | What the entry does not show |

The commit is not a field, because a file cannot contain the ID of its own commit. `git log --follow -- FILE` gives it.

**Governed** are `tests/contract/`, `tests/test_pci02a_*.py` and, once it exists, `piarun/`. A governed file without an entry fails CI. Inherited tests are never moved or copied into these
places.

## Sources

| Type | Allowed for |
|---|---|
| `provider-documentation`, `sdk-model`, `standard`, `law` | Everything |
| `requirement` | Everything: this repository's specifications, tickets, `AGENTS.md`, `GLOSSARY.md`, a rule ID with the behaviour that users expect |
| `observed-output` | Description of formats: generated reports, command output, exit codes |
| `local-code` | Code of category P4 in the [inventory](PCI-01/PCI-01-PROVENANCE-INVENTORY.csv) |
| `inherited-source` | Only `adapter`, `regression-test` and `tool`, which have to connect to the inherited code or to repair it. **Never** for a component, a contract test or a description |

- An existing format is described from observed files, not from the code that writes it ([reason](PCI-01/PCI-01-LICENCE-ASSESSMENT.md#limits-of-the-case-for-this-project)).
- An expected result comes from documentation or a requirement. Output of the product may be compared with it, but is never copied as the expectation.
- Using a source is something else than having seen it. Exposure is recorded even if the source was not used.

## AI tools

`author` names the tool, the input it got and whether the session had read inherited code. A rewrite of inherited code by an AI tool is not independent and gets no entry as such. Rule texts,
templates, viewer and conditions are written in sessions without that exposure.

## Excluded paths

Every audit tool takes `unread()` from `tools/pci_exclusions.py`. It covers the exclusions of `AGENTS.md`; the only exception is the list `READABLE_SOURCE` there. Its one file was replaced by ticket 29, but the entry stays: the audited upstream revision has the file, and its lines must still be compared.

## What a ledger entry does not prove

It is evidence of how something was made. It proves neither ownership nor licensing autonomy; those are decided in PCI-12.
