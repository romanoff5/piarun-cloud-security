# Changes to Scout Suite

Piarun Cloud Security is a modified version of Scout Suite. This list names the changes with their dates, as section 2(a) of the GNU General Public License, version 2,
asks for. It starts from Scout Suite revision `7909f2fc6186063e5c9e7ddef8c4d7d1072c8f3d`. All changes were made by romanoff5; the
[Git history](https://github.com/romanoff5/piarun-cloud-security/commits/main) names every changed file.

| Date | Changed |
|---|---|
| 2026-10-30 to 2026-10-31 | Packaging and versions of the AWS dependencies |
| 2026-11-01 | Python 3.11, life cycle of asynchronous work, one client for each session, reading of all pages, status of the collection in the results. AWS collectors for S3, CloudFront, SQS, EFS, CloudTrail, ACM, RDS, KMS and Config. Evidence for each rule, optional rulesets, a partial CIS 7.1.0 profile. Version number in saved reports, protection of the viewer and the report server |
| 2026-11-02 to 2026-11-03 | Safe reading of SQLite reports. New AWS services: Access Analyzer, GuardDuty, Organizations, Security Hub, EKS, ECS, ECR, WAF, Inspector, Macie, Backup, Systems Manager, Identity Center, Network Firewall, Bedrock. Install and selection scripts |
| 2026-11-13 to 2026-11-14 | More AWS rules for CloudWatch, EC2, ACM, ECS, IAM, RDS Proxy, Backup, Athena, Glue and S3. Coverage of each service and Region. Graph of IAM relationships. Signed snapshots |
| 2026-11-15 to 2026-11-16 | Attack paths, confidence and evidence cards, comparison of snapshots in the report |
| 2026-12-24 | New versions of the bundled web libraries and Python packages |
| 2026-12-25 | Tests, corrections and remediation texts for the AWS rules. Generated least-privilege policy, check of permissions, export and comparison of findings. New AWS services: API Gateway, OpenSearch, Step Functions, EventBridge, Kinesis, MSK, SageMaker, Cognito, DocumentDB. Product name and design of the report |
| 2026-12-25 | Rules for public S3 bucket policies, for TLS policies of Classic Load Balancers and for secrets in configuration find cases that they missed |
| 2026-12-25 | Missing data is reported as incomplete and no longer as passed or flagged. Reports are written completely or not at all (exit code 109). Items of lists are named by their content. Large reports open in the browser. The values of environment variables of Google Cloud functions are no longer stored. License texts and notices in every report |
| 2026-12-26 | Managed IAM policies are judged in every form that AWS accepts. The package `piarun` is part of the wheel and the source distribution; no scan uses it yet |
| 2026-12-26 | A scan of Google Cloud that cannot list the projects is incomplete |
| 2026-12-26 | Option `--engine` for all providers. With `--engine piarun` the new engine evaluates the rules; without the option nothing changes |
| 2026-12-26 | The new engine evaluates the rules of every scan. The report names the engine, and a comparison of two reports warns if they had different ones |
| 2026-12-26 | The engine of Scout Suite and the option `--engine` are gone. A skipped API Gateway, DocumentDB or Step Functions is reported as not assessed and no longer as not in use. Of `0.0.0.0/0` and ranges inside of it, only `0.0.0.0/0` is reported |

A release with changed files adds a line.
