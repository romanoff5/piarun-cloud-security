# Ticket 112: one sentence about `NotPrincipal`

The file is `given/112/secretsmanager-secret-policy-public.json`. Write the result to `out/112/`, with a short `NOTES.md`. The [guide](WRITING-GUIDE.md) applies. This is a rule of our own and not an inherited one; change only what is wrong.

The rationale says that a policy which "uses NotPrincipal" allows any principal. AWS does not support `NotPrincipal` together with `Allow`, and does not say whom such a statement lets in ([page](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_notprincipal.html)). The scan answers "unknown" for it now, as for an unreadable policy, so the rule does not flag it and the finding is incomplete.

The rationale has to say that. Add the page to the references. Everything else stays: title, remediation, path, conditions, proof.
