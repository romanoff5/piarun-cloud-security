# Notice

Piarun Cloud Security is a modified version of [Scout Suite](https://github.com/nccgroup/ScoutSuite), copyright NCC Group and the
Scout Suite contributors. Both are licensed under the GNU General Public License, version 2 ([LICENSE](LICENSE)).

- Based on Scout Suite revision `7909f2fc6186063e5c9e7ddef8c4d7d1072c8f3d`. The Git history before it is unchanged.
- Modified since 2026-10-30 by romanoff5. [CHANGES.md](CHANGES.md) lists the changes with their dates, the Git history every changed file.
- The project is independent. NCC Group does not maintain or endorse it.

## Where the names of the original remain

The product name is Piarun Cloud Security. The names Scout Suite and NCC Group remain only in these places:

| Reason | Where | Rule |
|---|---|---|
| Required by the license | This file, LICENSE, the attribution in the README, in the report's footer and About dialog, the authors of the package | Do not remove |
| Technically necessary | The `ScoutSuite` package, the `scout` and `scout-report` commands, `scoutsuite-*` report folders and files, CSS and JavaScript names, schema and signature identifiers, the former repository in the rollback list of the install scripts | Rename only with a migration: existing imports, scripts, reports and signatures depend on them |
| Frozen for now | The descriptions of the Azure and GCP rulesets, which say "considered standard by NCC Group" | Change with the deferred Azure and GCP migration; a preservation test guards these files |
| Historical or a source | Git history, `docs/modernization`, `docs/releases`, links to upstream issues in code comments, NCC Group research cited by rules | Keep as written |

Any other use is obsolete branding. `tests/test_product_identity.py` checks the visible texts.

## The package `piarun`

The folder `piarun` was written for this project and replaces the inherited program step by step. It is part of this product and has the same license. How each file was made is
recorded in the folder `docs/pci/ledger` of the [repository](https://github.com/romanoff5/piarun-cloud-security/tree/main/docs/pci/ledger).

## Parts taken from other projects

| Part | Source | License |
|---|---|---|
| `docker/` (container files) | Jason Ross, 2020, contributed to Scout Suite. Scout Suite removed the notice on 2020-09-06 (`2967a658c`); it is restored because the files descend from that contribution | BSD 3-Clause, [docker/LICENSE](docker/LICENSE) |
| The list of error codes in `is_throttled`, `ScoutSuite/providers/aws/utils.py` | [botocore](https://github.com/boto/botocore), `botocore/retries/standard.py`. Botocore, copyright 2012-2022 Amazon.com, Inc. or its affiliates. All Rights Reserved | Apache 2.0, [licenses/Apache-2.0.txt](licenses/Apache-2.0.txt) |
| The method `manage_object`, `ScoutSuite/providers/base/provider.py` | [Opinel](https://github.com/nccgroup/opinel), `opinel/utils/globals.py`, NCC Group. Changed to work with objects | GPL 2.0, [LICENSE](LICENSE) |
| `CODE_OF_CONDUCT.md` | Follows the wording of the [Contributor Covenant](https://www.contributor-covenant.org), version 1.4, by its authors | See its website |

## Bundled files of other projects

`ScoutSuite/output/data/includes.zip` contains these files for the offline report. [report_assets.json](tools/report_assets.json)
lists each file with its hash.

| Project | License |
|---|---|
| Bootstrap | MIT |
| Bootswatch themes | MIT |
| Handlebars | MIT |
| jQuery | MIT |
| Font Awesome Free | Icons CC BY 4.0, fonts SIL OFL 1.1, code MIT |

The files of the first four projects carry their copyright notices. The CSS and JavaScript files of Font
Awesome were already without one in Scout Suite, so it is given here: Font Awesome Free 5.6.3 by @fontawesome, https://fontawesome.com, copyright Fonticons, Inc., license:
https://fontawesome.com/license/free (icons: CC BY 4.0, fonts: SIL OFL 1.1, code: MIT). The files are used without changes to the icons.

Every report contains the license of this project and the notices of the bundled files in the folder `inc-scoutsuite/licenses`, and links them in its footer.

The Piarun mark and favicon belong to the owner of this project. The other line icons of the report were drawn for it
([details](docs/design/DESIGN_SYSTEM.md)).

Rules that name CIS controls contain only control numbers, not the
text of the CIS Benchmarks.
