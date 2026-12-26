"""Checks of an account beyond IAM itself: the security contact, and the review of role trusts by AWS. All are read-only."""
import json

from botocore.exceptions import ClientError

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, run_concurrently
from piarun.providers.run_context import get_current_run_context

HOME_REGIONS = {'aws': 'us-east-1', 'aws-us-gov': 'us-gov-west-1', 'aws-cn': 'cn-north-1'}
ROLES, PAGES, PAGE_SIZE, ISSUES = 25, 5, 100, 12


def _contact_status(response):
    contact = response.get('AlternateContact') if isinstance(response, dict) else None
    address = contact.get('EmailAddress') if isinstance(contact, dict) else None
    return 'configured' if isinstance(address, str) and address.strip() else 'unknown'


def _trust_documents(roles):
    """{ARN: trust document as JSON, or None} for the roles that an OIDC provider can assume."""
    documents = {}
    for arn, role in sorted(roles.items()):
        if isinstance(role, dict) and role.get('p4b2_oidc_claims_status') not in (None, 'not_applicable'):
            wrapper = role.get('assume_role_policy')
            document = wrapper.get('PolicyDocument') if isinstance(wrapper, dict) else None
            documents[arn] = json.dumps(document, sort_keys=True) if isinstance(document, dict) else None
    return documents


def _validate(client, document):
    """Every finding of ValidatePolicy for a trust document. More pages than expected are an error."""
    findings, following = [], {}
    for _ in range(PAGES):
        response = client.validate_policy(
            policyDocument=document, policyType='RESOURCE_POLICY',
            validatePolicyResourceType='AWS::IAM::AssumeRolePolicyDocument',
            maxResults=PAGE_SIZE, **following)
        if not isinstance(response, dict) or not isinstance(response.get('findings'), list):
            raise ValueError('P4B2ValidatePolicyMalformed')
        findings.extend(response['findings'])
        if not response.get('nextToken'):
            return findings
        following = {'nextToken': response['nextToken']}
    raise ValueError('P4B2ValidatePolicyPageCap')


def _verdict(findings):
    found = [finding for finding in findings if isinstance(finding, dict)]
    types = {finding.get('findingType') for finding in found}
    issue_codes = sorted({
        finding['issueCode'] for finding in found
        if finding.get('findingType') in ('ERROR', 'SECURITY_WARNING') and isinstance(finding.get('issueCode'), str)})
    status = ('error' if 'ERROR' in types else
              'security_warning' if 'SECURITY_WARNING' in types else
              'validated')
    return {'status': status, 'issue_codes': issue_codes[:ISSUES]}


class IAMAccountFacade(AWSBaseFacade):
    async def get_security_alternate_contact_status(self, partition='aws'):
        """Read-only account:GetAlternateContact, never store contact PII."""
        home = HOME_REGIONS.get(partition)
        client = AWSFacadeUtils.get_client('account', self.session, home) if home else None
        if client is None:
            return 'unknown'
        try:
            return _contact_status(await run_concurrently(
                lambda: client.get_alternate_contact(AlternateContactType='SECURITY')))
        except Exception as exc:
            code = exc.response.get('Error', {}).get('Code') if isinstance(exc, ClientError) else None
            if code in ('ResourceNotFoundException', 'ResourceNotFound'):
                return 'missing'
            AWSFacadeUtils.record_listing_failure('iam', exc, 'GetSecurityAlternateContact')
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('partial', 'iam', 'SecurityContactUnverified')
        return 'unknown'

    async def validate_p4b2_role_trusts(self, roles, partition='aws'):
        """Advisory Access Analyzer ValidatePolicy, never effective-authorization proof.

        No raw analyzer finding details or role trust policies are persisted in
        result metadata; the trust document is sent only to AWS validation API.
        """
        region = HOME_REGIONS.get(partition)
        documents = _trust_documents(roles) if region is not None and isinstance(roles, dict) else {}
        results = {arn: {'status': 'unknown', 'issue_codes': []} for arn in documents}
        client = AWSFacadeUtils.get_client('accessanalyzer', self.session, region) if documents else None
        if client is None:
            return results
        for arn, document in list(documents.items())[:ROLES]:
            if document is None:
                continue
            try:
                results[arn] = _verdict(await run_concurrently(
                    lambda document=document: _validate(client, document)))
            except Exception as exc:
                AWSFacadeUtils.record_listing_failure('iam', exc, 'P4B2AccessAnalyzerValidatePolicy')
        return results
