# Declaring rule evidence

Every enabled AWS rule must name an `evidence_policy`; `tests/test_p6b_rule_evidence.py` fails otherwise. Rules without a
dedicated classifier use `aws-observed-fields-v1` and list the collected fields that their verdict depends on:

```json
"evidence_policy": "aws-observed-fields-v1",
"evidence": {
    "resource": "iam.users.id",
    "fields": {"MFADevices": "list", "login_profile_collection_status": ["complete"]},
    "applies": {"Type": ["application"]}
}
```

- `resource`: the assessed resource. It is the rule's `path` or a prefix of it.
- `fields`: each must match, otherwise the resource is `unknown` and the finding is `incomplete`. A dotted name reads a
  nested value. The expected value is a type (`boolean`, `number`, `string`, `list`, `object`), a list of allowed values,
  or `recorded` when any stored value will do, including null.
- `applies` (optional): a resource that does not match is `not_applicable`, unless the rule flagged it. `absent` means
  that the field must not exist.

The rule's `conditions` still decide what is flagged. The policy only decides whether the rule had the data to decide.
Declare a field that the collector leaves out, sets to null or marks as failed when AWS denies the call. If a denied call
looks the same as an empty answer, fix the collector first.

Collection status fields added for this purpose:

| Resource | Field | Values |
|---|---|---|
| IAM password policy | `collection_status` | `success`, `absent`, `failed` |
| IAM user | `login_profile_collection_status` | `complete`, `failed` |
| CloudFormation stack | `description_collection_status` | `complete`, `failed` |
| RDS snapshot | `attributes_collection_status` | `complete`, `failed`, `unknown` |
| VPC subnet | `flow_logs_inventory_status` | `complete`, `failed` |
| Config, per Region | `recorders_inventory_status` | `complete`, `partial`, `failed`, `unknown` |

A report saved before these fields existed has no proof that the data was read. When it is evaluated again with
`--local`, its findings stay visible and the affected rules are marked `incomplete`.
