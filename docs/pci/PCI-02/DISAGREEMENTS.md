# Disagreements between documentation and product

Found by independent expectations in PCI-02. They are not adjusted in the tests and not repaired in this phase; the owner decides.
[Charter](../../../.scratch/pci-programme/spec.md), [specification](../../../.scratch/pci-02/spec.md).

| ID | Expectation and source | Product | State |
|---|---|---|---|
| X-01 | A Google Cloud bucket with a binding for `allUsers` is public unless public access prevention is enforced. The value `inherited` is the default and prevents nothing by itself ([documentation](https://cloud.google.com/storage/docs/public-access-prevention)) | `cloudstorage-bucket-allUsers` and `cloudstorage-bucket-allAuthenticatedUsers` treat `inherited` like `enforced`, so an open bucket with the default setting counts as clean | Provider is frozen. Possible false clean result; needs a decision |
| X-02 | `result_format` names the format of the file | Always `json`, also in SQLite files | Harmless; described in the [contracts](../EXTERNAL-CONTRACTS.md) |
| X-03 | `--local` is offered for every provider ([roadmap of the modernization](../../modernization/ROADMAP.md)) | Works for AWS only. Other providers end with exit code 102, because their constructors need credentials | No wrong result, but a missing function. The repair needs changes in frozen providers |
