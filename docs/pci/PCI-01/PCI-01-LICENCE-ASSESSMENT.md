# PCI licence assessment

Revision 2, 2026-12-25. **This is a technical inventory, not legal advice.** The license was not changed and no notice was removed. The
[programme charter](../../../.scratch/pci-programme/spec.md) sets the frame: independence is the goal, a license change is not. Keeping the GPL by choice is a valid
result.

Two different subjects are kept apart:

- **[Part A](#part-a-distribution-today)**: what applies to what is distributed *today*. Can be acted on now.
- **[Part B](#part-b-future-licensing-autonomy)**: what would have to be true for the owner to choose a license *later*. Decided in PCI-12.

Neither part stops engineering work. [What may continue](#what-may-continue-while-questions-are-open) says what each open question limits.

## Current license

| Evidence | Finding |
|---|---|
| `LICENSE` | Text of GPL version 2, the same blob as upstream |
| Upstream `setup.py` | "GNU General Public License v2 (GPLv2)" |
| "Any later version" | No such grant was found outside the license text in the whole history |
| History | GPLv2 added 2014-02-19 (`37d3fb0a1`); AGPLv3 from 2018-10-26 (`6fc086ae8`) to 2019-01-24 (`1d6df9b19`); GPLv2 since then |
| SPDX | **`GPL-2.0-only`** is the best supported identifier; `pyproject.toml` uses it |
| Notices in files | Upstream files have none. This repository has NOTICE.md, README and report attribution, and Git history |

## Part A: distribution today

GPL version 2 asks for its text, the notices, dated notices of changes and the source when copies are given to others. It does not restrict commercial use.
This reading should be confirmed by a lawyer where money or customers depend on it.

| Way out | Distribution? | State |
|---|---|---|
| Public GitHub repository and its source archives | Yes | License, NOTICE and history are there. L-02, L-10 |
| Wheel | When given to others | Checked: contains `LICENSE` and `NOTICE.md`, no Python dependencies. No change list and no Git history: L-05 |
| Source distribution | When given to others | Checked: contains `LICENSE`, `NOTICE.md`, tests and 13 files of `docker/`. L-02 |
| HTML report sent to a customer | Probably, for the viewer inside it | Checked: names license and origin in the footer and the About dialog; contains neither license text nor the notice for Font Awesome. L-03, L-09 |
| Container image | When given to others | None is published. L-02, L-04 |
| Assessment inside the owner's business; hosted service | Normally no | GPL version 2 has no clause for network use |

Polish law gives an additional reason for attribution: copies of a derivative work must name the author and title of the original (Article 2(5) of the Copyright Act),
and for computer programs the rights to be named as author still apply, because Article 77 excludes only points 3 to 5 of Article 16.

## Part B: future licensing autonomy

- Upstream names NCC Group. Its history has 128 author names. No contributor agreement or assignment was found.
- The 56,024 upstream lines counted by last author come from 74 addresses; 21% of them from company addresses. One person can have several addresses, and employment is not
  recorded. ([Why this number differs](PCI-01R-RECONCILIATION.md#denominators) from other line counts.)
- **Changing the license of inherited code would need the agreement of many holders.** It is not a realistic path. Independent implementation is.
- Local commits come from the owner under two display names.
- Licensing autonomy **cannot be supported today**: 62% of the production lines are inherited, and L-01, L-06, L-07, L-08 and L-11 are open.

## EU and Polish copyright law as design context

Read for this assessment in the original: [Directive 2009/24/EC](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32009L0024), the full judgment
[C-406/10](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62010CJ0406) (Grand Chamber, 2 May 2012, decided on the older Directive 91/250 with the same
wording in the relevant parts), and the Polish Copyright Act of 4 February 1994 in the consolidated text
[Dz.U. 2025 poz. 24](https://eli.gov.pl/api/acts/DU/2025/24/text/T/D20250024L.pdf). Two later amendments, Dz.U. 2026 poz. 1296 and 1477, change Articles 22¹, 35¹ and
127² only.

| Question | Directive | Polish act | Court, C-406/10 |
|---|---|---|---|
| What is protected? | Art. 1(2): expression in any form; not ideas and principles, also not those behind interfaces | Art. 74(2), the same; Art. 1(2¹): only the manner of expression, not ideas, procedures, methods | Functionality, programming language and data file format are not a form of expression of the program (39, 46, ruling 1) |
| Which acts need permission? | Art. 4(1): copying, translation, adaptation, distribution | Art. 74(4); Art. 2(2): use of a derivative work needs consent | Using source code of the language or format to build similar elements can be partial reproduction (43) |
| Studying a program | Art. 5(3): observe, study, test while using it lawfully | Art. 75(2)(2) | Allowed even if the licence says otherwise, if exclusive rights are respected (59, 62, ruling 2) |
| Decompilation | Art. 6: only for interoperability, with conditions | Art. 75(2)(3), 75(3) | - |
| Contract terms against study or decompilation | Art. 8: void | Art. 76: void | 53 |
| Texts around the program | Outside the directive | Ordinary works under Art. 1 | Single words, options and defaults are not creations; their choice, order and combination can be (66, 67). Copying from a manual can infringe if it takes its author's own expression (70, ruling 3) |
| Inspired or derived? | - | Art. 2(4): a work created by inspiration is not a derivative work | - |
| Collections | - | Art. 3: creative selection or arrangement is protected | - |

### Independent functional implementation and protected expression

| May be implemented again | Needs new expression | Needs care |
|---|---|---|
| Which AWS setting is checked, and when it counts as insecure | Rule descriptions, rationales, remediation texts | Selection and order of the whole rule set (L-11) |
| API calls, field names of cloud providers, thresholds from standards | Source code structure, comments, helper functions | Rule format and results format (L-06) |
| Reading and writing an existing file format | Templates, styles, scripts, documentation | Lists of rule IDs (L-06) |
| Flags, exit codes, stages of a scan | Tests and expressive fixtures | Code written with AI tools (L-07) |

### Limits of the case for this project

1. In the case it was not shown that the competitor had access to the source, and the answer rests on that (44, 61). **Here everyone has access.** Access is allowed by the
   GPL and does not forbid independent work, but the case does not prove independence either.
2. Paragraph 43 has a practical consequence: **a format must be described from observed files and published documents, not from the code that writes it.** This is a rule of
   the [independence standard](PCI-01-ROADMAP.md#independence-standard).
3. The Court left open that a language or file format may be protected as a work under Directive 2001/29 (45).
4. Other countries, database rights and trade marks were not examined.

## Third-party components

From the metadata of the last verified build with all providers, Python 3.11, 136 packages:

| License family | Examples | Note |
|---|---|---|
| Apache-2.0, about 50 packages | boto3, botocore, google-*, grpcio, kubernetes, requests | L-04 |
| MIT, BSD, ISC, PSF, ZPL | azure-*, cherrypy, urllib3, cryptography (or Apache-2.0) | Keep notices |
| MPL-2.0 | certifi | File-level terms |
| LGPL-2.0-or-later | crc32c, only through `oci` | Not in the AWS-only set |
| Not stated in metadata | tempora, through cherrypy | Check its source distribution |
| MIT, CC-BY-4.0, OFL-1.1 | Libraries and icons in the report | Named in [NOTICE.md](../../../NOTICE.md), L-09 |

Rules use CIS control numbers without the benchmark text. The AWS IP range list is published by AWS without a license statement.

## Open questions

IDs are stable; L-09 to L-11 are new in revision 2.

| ID | Part | Question | Proposed step |
|---|---|---|---|
| L-01 | B | Which terms cover contributions before 2014 and in the AGPL period? No record of consent was found | Only relevant while inherited code is distributed. Lawyer if a dispute arises |
| L-02 | A | The container files descend from files under BSD-3-Clause (Jason Ross, 2020). Upstream deleted that notice on 2020-09-06 (`2967a658c`). The files are in the public repository and in source distributions, not only in images | **Done** 2026-12-25: `docker/LICENSE` and NOTICE.md |
| L-03 | A | Does a delivered report need the license text beside the present notice? | **Text added** 2026-12-25 to every report; the legal answer is open |
| L-04 | A | May an image with GPL-2.0-only code and Apache-2.0 packages be distributed? The FSF regards the licenses as incompatible in one work; whether imports make one work is disputed | Publish no image until a lawyer has answered |
| L-05 | A | Are changes marked well enough for section 2(a) in a wheel without Git history? | **Done** 2026-12-25: [CHANGES.md](../../../CHANGES.md), in the package |
| L-06 | B | May the independent product keep formats, rule IDs and names? Single names and functional formats speak for it (39, 66); whole selections and use of the source against it (43, 67) | Keep them as external contracts, described from observation. Review before PCI-12 |
| L-07 | B | Who owns AI-assisted code, and is it independent? Scout Suite may be in training data | Record tool, input and sources; review of hits |
| L-08 | B | Can local code (P4), written for and next to GPL code, be licensed on its own? | Provenance check for each module; legal review where doubt remains |
| L-09 | A | Reports contain Font Awesome Free without its notice; its CSS and scripts have none. Fonts are OFL-1.1, icons CC-BY-4.0 | **Done** 2026-12-25: `inc-scoutsuite/licenses` in every report |
| L-10 | A | Short copied parts: a list of error codes "taken from" botocore (Apache-2.0) in `aws/utils.py`; a function copied from Opinel, an older tool, in `providers/base/provider.py`; a code of conduct that resembles a public template | **Done** 2026-12-25: Opinel is under GPL-2.0, like this project; named in NOTICE.md |
| L-11 | B | Is the selection and arrangement of the inherited rule set protected as a collection? | Build the rule list of PCI-06 from public standards and requirements, and record why each rule exists |

### What may continue while questions are open

| Work | Limited by an open question? |
|---|---|
| PCI-02, PCI-02A, PCI-03, PCI-04, PCI-05 | No |
| PCI-06, PCI-07 | No, if texts, templates and the rule list are made from public sources and recorded |
| Internal use and assessments for customers | No. For delivered reports see L-03 and L-09 |
| Publishing container images | Yes, L-04 |
| Saying that the product is legally independent, or changing its license | Yes: L-01, L-06, L-07, L-08, L-11 and the gate PCI-12 |

## Conclusions

1. Transitional releases stay `GPL-2.0-only` with all notices.
2. Independence comes from independent implementation, not from relicensing, renaming or gradual editing.
3. Technical independence and licensing autonomy are separate questions. Similarity numbers, the amount of change and the end of upstream maintenance answer neither.
4. Four distribution questions (L-02, L-03, L-05, L-09) have cheap precautions that need only the owner's approval. Approved and done on 2026-12-25.
5. Removing inherited code from the current tree does not remove it from the Git history or from released versions. Those keep their license.
