# PCI-07 Reporting: acceptance

Accepted by the owner on 2027-01-02 (E-121). Requirements: [roadmap](../PCI-01/PCI-01-ROADMAP.md#pci-07-reporting---effort-xl). Last full CI:
[run 53225932002](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53225932002) on `c6fe9d591`, passed on Linux and Windows. Later commits change documentation only.

| Area | Evidence |
|---|---|
| Visual regression | Gate `report_appearance`, 102 images. Approved: E-112 and, in advance, E-116 |
| Design system | `tools/verify_report_design.py`, part of the gate `report_e2e` |
| Evidence completeness | `verify_page_fields.py`, `verify_old_pages.py`, `verify_finding_pages.py`. Visible differences: E-108 to E-111, E-113 |
| Large reports | `verify_report_budgets.py` and `verify_large_pages.py`, [ticket 46](../../../.scratch/pci-01r/issues/46-large-reports.md#acceptance-checked-2027-01-02) |
| Offline | The browser gates refuse every other request, from files and from the loopback server |
| Historical reports | Schema 0 and 1, JavaScript and SQLite: `verify_finding_pages.py`, `tests/test_pci02a_earlier_reports.py` |
| Security | Gate `xss_browser`, hostile values in the page gates, limits for hostile reports (E-117) |
| Failure | [Ticket 40](../../../.scratch/pci-01r/issues/40-results-writer.md) |

## Known limits at the acceptance

- The switch to the new finding pages and the limits of ticket 46 had tests and the full CI, but no separate review.
- Display filters, and the resource pages of the providers other than AWS, still use the former templates.
- The removal of the former templates (E-119) and of the former frame (E-120) belongs to PCI-11.
- Nobody has tried the report with a screen reader. Printing a long list prints the open page only.
- The acceptance removes the condition of the phase for the default switch of [ticket 47](../../../.scratch/pci-01r/issues/47-scan-application.md). Its own gates still have to pass.
