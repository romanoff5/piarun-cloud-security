# 103 — D-27: Google Cloud without projects is a gap

Status: done
Phase: PCI-02A. Size: S. Blocked by: -.
Approval: the owner, 2026-12-26 (E-43), as one narrow repair in a frozen provider.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

X-34 in the [disagreements](../../../docs/pci/PCI-02/DISAGREEMENTS.md): if the projects cannot be listed, the report says so.

## Result

- Two answers of Google, "The service is currently unavailable" and "Internal error encountered", gave only a warning. Now they are logged as an error, as every other failure of this request. So each service of the
  scan gets a gap (`partial`, `UnclassifiedError`), its findings are incomplete, and the exit code is 200 instead of 0.
- The same is true if only the projects of one folder cannot be listed.
- `_get_projects_recursively` in `ScoutSuite/providers/gcp/facade/base.py` is the only change of the product. No new request, no repetition of a request, no new permission.
- The other warnings of this file were read: they do not hide data, because the service is then scanned anyway.

## Tests

`tests/gap_samples.py`, G-25: a scan in which Google cannot list the projects. It failed with the former code.

`tests/test_m07_deferred_provider_preservation.py` guards the frozen providers. It allows exactly the new content of this one file.

## Rollback

Revert the commit.
