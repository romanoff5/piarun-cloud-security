# Notes for ticket 33

Written by the writer of the rules, one part for each batch. Its links and names of folders belong to its own folder.

## Batch 1: password policy and root user

Eleven complete rule files: the given fields word for word, and the new ones. Nothing in `given/` was changed.

`given/33/` and the requirement got a batch 4 while I was writing. I wrote none of it, because the task says that batch 4 waits for the owner.

### Open questions

1. **`iam-password-policy-minimum-length`, accounts without a policy.** The scan puts in the length `1`, and AWS asks for eight characters. With an argument of `8` or less, such an account would be reported and the title would be wrong. With `14` it is right.
2. **Rules about characters, accounts without a policy.** The AWS default asks for three of four kinds, but the four rules report all four as not required. Each finding is true on its own, and the rationale names the default. Is this intended?

Neither holds up a file.

### Given texts

No source contradicts one. Incomplete: the remediation of `iam-password-policy-no-expiration` does not say that a maximum age counts at once. Users with an older password must change it at the next sign-in.

### What I found

- **`root-user-tasks.html` has moved.** It leads to `id_root-user.html`, which has the list of tasks and is in `references` instead.
- **Root user and policies.** No policy of IAM limits the root user. Service control policies of AWS Organizations do so in member accounts. The texts therefore say "no IAM policy".
- **Password use.** `password_last_used` also counts sign-ins to other websites of AWS, not only to the console.
- **Signing certificates.** AWS says that some services use them to check signed requests, and gives no list. The page of the credential report explains the column only, so the reference is `API_UploadSigningCertificate`.
- **NIST SP 800-63B-4, section 3.1.1.2,** forbids rules about kinds of characters and a regular change, and asks for a change if there is evidence of a compromise. It asks for 15 characters if the password is the only factor. The text about length does not mention this, because the requirement names no NIST source there.

### Conditions

- The rules with one Boolean ask `this` with `false`. No value is unknown.
- `iam-root-account-used-recently` asks `notNull` before `newerThan`, so that no value is secure. A text such as `no_information` or `N/A` is unknown, as the table says for a text that is no date. AWS writes these two texts into its report, so the scan has to turn them into no value.
- Certificates and keys: one `true` is enough, also if the other one has no value.
