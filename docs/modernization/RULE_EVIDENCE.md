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
  nested value. The expected value is a type (`boolean`, `number`, `string`, `text`, `list`, `object`), a list of allowed
  values, or `recorded` when any stored value will do, including null.
- `string` or `text`: `string` is for a value that AWS or a collector sets. It takes the words `unknown`, `failed`, `denied`,
  `partial`, `unavailable` and `n/a`, in any case, for a value that could not be read. `text` is for text that a customer
  chose, as a name: every text that is not empty was read. If one of these words is a real answer of AWS, list the values.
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
| Security group | `default_group_use` | `known`, `none`, `unknown`; `not_applicable` for a group that is not a default one or has lost its initial rules |
| Security group | `open_group_use` | `known`, `none`, `unknown`; `not_applicable` for a group without a port that is open to everyone |
| Config, per Region | `recorders_inventory_status` | `complete`, `partial`, `failed`, `unknown` |

A report saved before these fields existed has no proof that the data was read. When it is evaluated again with
`--local`, its findings stay visible and the affected rules are marked `incomplete`.

## Policies with a classifier

Other policies have a classifier: a function that says for one resource whether it is secure, insecure, unknown or not
applicable. Each policy belongs to one service, in `ScoutSuite/core/evidence/SERVICE.py`. The module has these tables:

| Table | Content |
|---|---|
| `POLICIES` | Policy and classifier |
| `BOUND` | Policies whose classifier depends on the rule file or its arguments |
| `AROUND` | Policies of rules that point at one value, whose classifier needs the object around it |
| `CLAIMS` | What a finding claims, for example `POTENTIAL_ATTACK_PATH`. It limits how sure a finding can be |
| `FACTS` | Attributes of a resource that a report may show. Never add one that can hold a secret |

To add a policy, write the classifier and its entry in the module of the service that the `path` of the rule begins with.
`ScoutSuite/core/evidence/owners.py` lists the services and refuses a policy that two of them own. A policy without an entry
in `CLAIMS` claims an observed configuration, which can reach the confidence `HIGH`. **Name a claim if the evidence only
correlates collected data and does not observe the risk itself.**

A rule file of a user can name every policy that exists here. It needs no other field: the claim comes with the policy.
