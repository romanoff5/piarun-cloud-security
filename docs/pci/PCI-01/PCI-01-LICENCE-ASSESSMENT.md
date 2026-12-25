# PCI-01 Licence assessment

**Technical inventory is not legal advice.** The license was not changed in PCI-01. The [programme charter](../../../.scratch/pci-programme/spec.md)
sets the frame: independence is the goal, a license change is not. Keeping the GPL by choice stays a valid result.

## Current license

| Evidence | Finding |
|---|---|
| `LICENSE` | Text of GPL version 2, the same blob as upstream |
| Upstream `setup.py` | "GNU General Public License v2 (GPLv2)" |
| "Any later version" | No such grant was found outside the license text in the whole history |
| History | GPLv2 added 2014-02-19 (`37d3fb0a1`); AGPLv3 from 2018-10-26 (`6fc086ae8`) to 2019-01-24 (`1d6df9b19`); GPLv2 since then |
| SPDX | **`GPL-2.0-only`** is the best supported identifier; `pyproject.toml` uses it |
| Notices in files | Upstream files have none. This repository has NOTICE.md, README and report attribution, and Git history |

## Copyright holders

- Upstream names NCC Group. Its history has 128 author names. No contributor agreement or assignment was found.
- The 56,024 upstream lines still in production were last written from 74 author addresses. 21% come from company addresses. One person can have
  several addresses, and employment is not recorded.
- Local commits come from the owner under two display names.

**Changing the license of inherited code would need the agreement of many holders.** It is not a realistic path. Independent replacement is.

## How use changes the duties

Reading of GPL version 2, to be confirmed by a lawyer:

| Use | Distribution of the program? | What to do |
|---|---|---|
| Assessments run inside the owner's business | No | Nothing extra. Commercial use is allowed |
| Managed service or hosted SaaS | Normally no, because users get no copy | Keep notices in the interface. Unlike the AGPL, version 2 has no network clause |
| **Sending an HTML report to a customer** | Possibly: the report contains the viewer's scripts, styles and templates | See L-03 |
| Wheel, installer, container image, copy on customer systems | Yes | Give the license, notices, statement of changes and complete source of the same version |

## EU software copyright as design context

| Source | Content | Meaning for the programme |
|---|---|---|
| [Directive 2009/24/EC](https://www.legislation.gov.uk/eudr/2009/24/body/adopted?view=plain), Article 1(2) | Protects the expression of a program in any form. Ideas and principles behind its elements and interfaces are not protected | What a scan checks and how a rule decides may be implemented again |
| Article 4(1) | Copying, translating, adapting and other alteration need the holder's permission | A translated or restructured copy stays a derived work. The GPL gives this permission, on its terms |
| Article 5(3) | A lawful user may observe, study and test the running program to find its ideas and principles | Supports tests of today's behaviour |
| Article 6 | Decompilation without permission, only for interoperability and under strict conditions; the result may not be used for a program with substantially similar expression | Hardly relevant: the source is public |
| Court of Justice, [C-406/10](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62010CJ0406), SAS Institute v World Programming, 2 May 2012 | Functionality, programming language and the format of data files are not protected as expression of a program under the software directive | Supports own readers and writers for existing formats |

What this does **not** settle:

- In the SAS case the developer had no access to the source code. Here everybody does. Access does not forbid independent work, but the case does not
  prove it either. The [ledger](PCI-01-ROADMAP.md#independence-standard) has to.
- Rule descriptions, rationales, documentation, styles and templates are not only function. They can be protected as texts or designs of their own.
  They need new wording from public sources, not a paraphrase.
- The selection and order of a large rule collection may raise questions of its own (L-06).
- Poland has implemented the directive in its Copyright Act; that text and other countries where the product is distributed were not examined.

The directive was read for this audit. EUR-Lex did not deliver the judgment, so its row rests on the charter, search results from the Court's press
release, and secondary summaries. Read the judgment before relying on it.

## Third-party components

From the metadata of the last verified build with all providers, Python 3.11:

| License family | Examples | Note |
|---|---|---|
| Apache-2.0, about 50 packages | boto3, botocore, google-*, grpcio, kubernetes, requests | L-04 |
| MIT, BSD, ISC, PSF, ZPL | azure-*, cherrypy, urllib3, cryptography (or Apache-2.0) | Keep notices |
| MPL-2.0 | certifi | File-level terms |
| LGPL-2.0-or-later | crc32c, only through `oci` | Goes away if Oracle Cloud support does |
| Not stated in metadata | tempora, through cherrypy | Check its source distribution |
| MIT, CC-BY-4.0, OFL-1.1 | Libraries and icons in the report | Named in [NOTICE.md](../../../NOTICE.md) |

The wheel does not contain Python dependencies. A container image does.

Other content: rules use CIS control numbers without the benchmark text. The AWS IP range list is published by AWS without a license statement.
`aws/utils.py` has a list of error codes marked as taken from botocore (Apache-2.0). `providers/base/provider.py` has a function copied from
Opinel, an older library by Scout Suite's authors. The code of conduct resembles a public template; its source is not named.

## Open questions

| ID | Question | Why it is open | Proposed step |
|---|---|---|---|
| L-01 | Which terms cover contributions made before 2014 and in the AGPL period? | No license file at first; no record of consent for the changes | Lawyer, only if inherited code will be distributed for long |
| L-02 | Do the container files need the BSD-3-Clause notice of Jason Ross (2020)? | Upstream deleted `docker/LICENSE` on 2020-09-06 (`2967a658c`), but files from before remain. BSD-3-Clause asks to keep the notice | Restore the notice, or replace `docker/` early. Low cost. Not done here, since it was not requested |
| L-03 | Is a delivered HTML report a distribution of GPL code, and is the notice in its footer enough? | The report carries the viewer, but not the license text | Lawyer. Adding the license text to the report folder is a cheap precaution |
| L-04 | May a container with GPL-2.0-only code and Apache-2.0 packages be distributed? | The FSF considers the two licenses incompatible in one work. Whether imports make one work is disputed. Upstream has the same question | Lawyer, before publishing any image. Until then publish no images |
| L-05 | Is the record of changes sufficient for section 2(a), which asks for dated notices in changed files? | NOTICE.md and Git have the dates; an installed wheel has no Git history | Add a change list to the package |
| L-06 | Which parts of formats, IDs and names may the independent product keep? | Interoperability is intended, but protection of names, structure and rule texts depends on the law that applies | Ledger rule for each kind of material; legal review where doubt remains, before PCI-04 |
| L-07 | Who owns AI-assisted code, and can it count as independent? | Depends on law and on what the tool was shown. Scout Suite is public and may be in training data | Record tool, input and sources: [independence standard](PCI-01-ROADMAP.md#independence-standard); legal review where doubt remains |
| L-08 | Can local code (P4) be licensed on its own? | It was written for and next to GPL code | Provenance check for each module; legal review where doubt remains |

## Conclusions

1. Transitional releases stay `GPL-2.0-only` with all notices. Any later license choice is a separate decision of the owner.
2. The goal is possible only by independent implementation, not by relicensing, renaming or gradual editing.
3. **Technical independence and licensing autonomy are separate questions**, and PCI-12 answers both. Neither follows from similarity numbers, from the
   amount of change, or from upstream no longer being maintained.
4. Licensing autonomy cannot be supported today. 61% of the production lines are inherited, and L-01 to L-08 are open.
5. Removing inherited code from the current tree does not remove it from the Git history or from released versions. Those keep their license.
