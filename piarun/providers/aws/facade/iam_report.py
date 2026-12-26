"""The credential report and the MFA devices of an account, and how lists of IAM are read."""
import asyncio
import csv
import io
import logging

from piarun.providers.aws import AWSFacadeUtils, IncompleteList, report_failure, run_concurrently
from piarun.providers.aws.facade.iam_principals import IAMPrincipalsFacade
from piarun.providers.aws.facade.listings import every_page
from piarun.providers.aws.gaps import error_code

ATTEMPTS, SECONDS_BETWEEN = 3, 0.1


async def _is_ready(client):
    """Ask AWS to make the report, until it is made."""
    for attempt in range(ATTEMPTS):
        if attempt:
            await asyncio.sleep(SECONDS_BETWEEN)
        answer = await run_concurrently(client.generate_credential_report)
        if answer.get('State') == 'COMPLETE':
            return True
    return False


async def _rows(client):
    answer = await run_concurrently(client.get_credential_report)
    return list(csv.DictReader(io.StringIO(answer['Content'].decode('utf-8'))))


class IAMReportFacade(IAMPrincipalsFacade):
    def _failed(self, operation, error, **asked):
        AWSFacadeUtils.record_listing_failure('iam', error, operation)
        place = ''.join(f' {name}={value}' for name, value in asked.items())
        report_failure(f'IAM {operation}{place} failed: {type(error).__name__}: {error}')

    async def _pages(self, method, key, **parameters):
        """A list of the account. What the base does not record itself is for the caller, which loses the whole list."""
        return await AWSFacadeUtils.get_all_pages('iam', None, self.session, method, key, **parameters)

    async def _listed(self, operation, method, key, **parameters):
        """The same, but a failure leaves a gap here and an IncompleteList."""
        try:
            return await self._pages(method, key, **parameters)
        except Exception as error:
            self._failed(operation, error, **parameters)
            return IncompleteList()

    async def _detail(self, operation, method, key, **owner):
        """A list of one user or group, or None if not all of it was read."""
        try:
            return await every_page(self._client(), method, key, **owner)
        except Exception as error:
            self._failed(operation, error, **owner)
            return None

    async def get_credential_reports(self) -> list[dict]:
        """The rows of the credential report. Without a report there are none, and a message or a gap says so."""
        client = self._client()
        if client is None:
            return IncompleteList()
        try:
            if await _is_ready(client):
                return await _rows(client)
        except Exception as error:
            if error_code(error) == 'ReportNotPresent':
                logging.getLogger('scout').warning('IAM has no credential report')
            else:
                self._failed('GetCredentialReport', error)
            return IncompleteList()
        report_failure(f'The credential report of IAM was not ready after {ATTEMPTS} requests')
        return []

    async def get_user_mfa_devices(self, username: str) -> list | None:
        """The MFA devices of a user, or None if they are unknown."""
        return await self._detail('ListMFADevices', 'list_mfa_devices', 'MFADevices', UserName=username)

    async def get_virtual_mfa_devices(self) -> list | None:
        """All virtual MFA devices, or None: with a part of them, the root user could seem to have a hardware device."""
        devices = await self._listed('ListVirtualMFADevices', 'list_virtual_mfa_devices', 'VirtualMFADevices')
        return None if isinstance(devices, IncompleteList) else devices
