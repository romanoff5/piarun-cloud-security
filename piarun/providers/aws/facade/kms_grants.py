"""Grants of a KMS key, with a status that says whether all of them were read."""
from botocore.exceptions import ClientError

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.run_context import get_current_run_context

PAGES, PAGE_SIZE, LONGEST_MARKER = 20, 100, 1024


def _add_grants(response, seen_ids, records):
    """Append the grants of a page. The reason if one of them, or the page, cannot be used."""
    rows = response.get('Grants') if isinstance(response, dict) else None
    if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
        return 'MalformedResponse'
    for row in rows:
        ident = row.get('GrantId') if isinstance(row, dict) else None
        if not isinstance(ident, str) or not ident or ident in seen_ids:
            return 'InvalidGrant'
        seen_ids.add(ident)
        records.append(row)
    return None


def _is_marker(following, truncated, seen_markers):
    return (truncated is True and isinstance(following, str) and following
            and len(following) <= LONGEST_MARKER and following not in seen_markers)


class KMSGrantsFacade(AWSBaseFacade):
    def _client(self, region):
        return AWSFacadeUtils.get_client('kms', self.session, region)

    def _grant_issue(self, region, error_code):
        context = get_current_run_context()
        if context is not None:
            status = 'denied' if error_code in (
                'AccessDenied', 'AccessDeniedException', 'NotAuthorizedException') else 'partial'
            context.record_collection_issue(status, 'kms', 'ListGrants' + error_code,
                                            region=region)

    async def get_grants_with_status(self, region: str, key_id: str):
        """P5 audit: bounded KMS ListGrants with an explicit completeness result.

        The generic paginator intentionally converts AccessDenied into [] for
        regular resource collections, so its result cannot establish an empty
        KMS grant inventory. Use the underlying read-only API directly.
        """
        client = self._client(region)
        if client is None:
            self._grant_issue(region, 'ClientConstructionFailed')
            return [], 'unknown'
        records = []
        reason = await self._read_grants(client, key_id, records)
        if reason is None:
            return records, 'complete'
        self._grant_issue(region, reason)
        return records, 'partial'

    async def _read_grants(self, client, key_id, records):
        """Append every grant to the records. The reason if not all of them could be read, or None."""
        seen_markers, seen_ids, args = set(), set(), {'KeyId': key_id, 'Limit': PAGE_SIZE}
        for _ in range(PAGES):
            try:
                response = await run_concurrently(lambda args=args: client.list_grants(**args))
            except Exception as exc:
                code = (exc.response.get('Error', {}).get('Code', 'ClientError')
                        if isinstance(exc, ClientError) else type(exc).__name__)
                report_failure('KMS ListGrants incomplete: ' + code)
                return code
            reason = _add_grants(response, seen_ids, records)
            truncated = response.get('Truncated') if reason is None else None
            if reason or truncated is False:
                return reason
            following = response.get('NextMarker')
            if not _is_marker(following, truncated, seen_markers):
                return 'InvalidPagination'
            seen_markers.add(following)
            args = {**args, 'Marker': following}
        return 'PageLimit'
