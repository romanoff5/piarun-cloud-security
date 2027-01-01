# AWS assessment examples

[Home](Home.md) | [Authentication](AWS-Authentication.md) | [Permissions](AWS-Permissions.md) | [CLI reference](CLI-Reference.md) | [Reports](Reports-and-Evidence.md)

All examples require written authorisation, an approved scope and a configured assessment identity. Commands use synthetic profile names. Use a fresh private output directory per assessment. Commands work in an activated Python environment on Windows or Linux unless a shell is explicitly named.

## 1. Baseline account assessment

```bash
aws sts get-caller-identity --profile audit
scout aws --profile audit --preflight
scout aws --profile audit --report-dir reports/baseline --report-name baseline --no-browser --strict-completeness
```

Confirm the account and ARN before running the scanner. Without --regions the scan covers available regions by default; preflight without a region checks the session's default region, not every region. Review global service evidence as well. A preflight failure needs investigation; a clean preflight does not prove complete coverage.

## 2. Targeted IAM and storage assessment

```bash
scout aws --profile audit --list-services
scout aws --profile audit --services iam s3 --regions eu-central-1 --preflight
scout aws --profile audit --services iam s3 --regions eu-central-1 --report-dir reports/iam-storage --report-name iam-storage --strict-completeness
```

Select service names from the installed scanner. Regional scope does not turn global services into regional resources. Do not interpret excluded services or regions as secure.

## 3. Cross-account customer engagement

Configure the client-audit role profile as described in [Authentication](AWS-Authentication.md). The customer attaches the two maintained policies and restricts trust to the approved source identity.

```bash
aws sts get-caller-identity --profile client-audit
scout aws --profile client-audit --preflight --regions eu-central-1 eu-west-1
scout aws --profile client-audit --regions eu-central-1 eu-west-1 --report-dir reports/client-audit --report-name customer-baseline --no-browser --strict-completeness
```

Verify the target account, not just the source login. Renew the source session if necessary. Retain the approved scope and access expiry separately from the report.

## 4. Multiple authorised accounts

Run one scan per named profile. This is not an organisation-wide discovery command. Example Bash loop; replace expected IDs with the authorised inventory:

```bash
for profile in audit-dev audit-prod; do
  case "$profile" in
    audit-dev) expected=111122223333 ;;
    audit-prod) expected=444455556666 ;;
  esac
  actual=$(aws sts get-caller-identity --profile "$profile" --query Account --output text) || exit 1
  [ "$actual" = "$expected" ] || { echo "Unexpected account for $profile"; exit 1; }
  scout aws --profile "$profile" --preflight --regions eu-central-1 || exit 1
  scout aws --profile "$profile" --regions eu-central-1 --report-dir "reports/$profile" --report-name "$profile" --no-browser --strict-completeness || exit 1
done
```

The example stops on a non-zero result. Check the ARN as well before approving the run; an account match alone does not establish the intended role. Keep reports separate, including across repeat runs. Do not enumerate or assume roles outside the approved inventory.

## 5. Constrained API rate and external traffic

```bash
scout aws --profile audit --regions eu-central-1 --max-workers 4 --max-rate 5 --no-cdn-range-update --report-dir reports/constrained --report-name constrained
```

The worker and rate settings constrain scanner activity; they are not a guarantee of zero throttling or a global limit across multiple processes. The bundled range catalogue may be stale. This is still a live cloud scan, not an air-gapped operation.

Only with explicit agreement, enable --external-waf-dns or --waf-domains for public DNS evidence. These options send domain names to the system resolver.

## 6. Remediation validation

Preserve the baseline. Use the same account, scope, ruleset and preferably scanner commit for a new live assessment:

```bash
scout aws --profile audit --regions eu-central-1 --report-dir reports/before --report-name audit --strict-completeness
scout aws --profile audit --regions eu-central-1 --report-dir reports/after --report-name audit --strict-completeness
scout-report compare reports/before/scoutsuite-results/scoutsuite_results_audit.js reports/after/scoutsuite-results/scoutsuite_results_audit.js --output comparison.json
```

Run the second scan after remediation, not immediately as a substitute for remediation. A no_longer_assessable result is not resolved. Review evidence, exceptions and coverage changes manually.

## 7. Offline reanalysis

Copy the entire report directory to a private working directory first. Example for an existing report named audit:

```bash
scout aws --local --report-dir reports/replay-copy --report-name audit --no-browser --strict-completeness
```

The copy must contain the saved results. Local mode reuses evidence and automatically permits overwriting the working results; it cannot discover current cloud configuration. Do not combine with --preflight. Keep the original unchanged.

## Assessment record

Record scanner commit/version, account and role, authorised scope, start/end time, ruleset, exception version, exit status, denied operations and coverage gaps. Preserve the original report securely. Review findings in business context; the scanner is not an exploit framework or compliance certification.
