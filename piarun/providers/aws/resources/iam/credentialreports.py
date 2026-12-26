"""The credential report: one resource for each user and one for the root user."""
from piarun.providers.aws import AWSResources, get_non_provider_id, map_concurrently, report_failure

ROOT = '<root_account>'
NO_DATE = ('N/A', 'no_information')
USES = ('password_last_used', 'access_key_1_last_used_date', 'access_key_2_last_used_date')
DATES = (*USES, 'password_last_changed', 'access_key_1_last_rotated', 'access_key_2_last_rotated')


def _is_enabled_for_root(device):
    return bool(device.get('EnableDate')) and device['User']['Arn'].endswith(':root')


class CredentialReports(AWSResources):
    async def fetch_all(self):
        self.update(await map_concurrently(self._parse_credential_reports, await self.facade.iam.get_credential_reports()))

    async def _parse_credential_reports(self, row):
        dates = {name: None if row.get(name) in NO_DATE else row.get(name) for name in DATES}
        report = {
            **row, **dates, 'id': get_non_provider_id(row['user']), 'name': row['user'], 'partition': self.facade.partition,
            'last_used': max((dates[name] for name in USES if dates[name]), default=None),
            'mfa_active_hardware': await self._has_hardware_mfa(row)}
        return report['id'], report

    async def _has_hardware_mfa(self, row):
        """None if it is unknown."""
        if row.get('mfa_active') != 'true':
            return False
        try:
            return await (self._root_has_hardware() if row['user'] == ROOT else self._user_has_hardware(row['user']))
        except Exception as error:
            report_failure(f'The MFA devices of {row["user"]} cannot be used: {type(error).__name__}: {error}')
            return None

    async def _root_has_hardware(self):
        """AWS does not list the devices of the root user. What no virtual device explains is hardware."""
        devices = await self.facade.iam.get_virtual_mfa_devices()
        return None if devices is None else not any(_is_enabled_for_root(device) for device in devices)

    async def _user_has_hardware(self, name):
        devices = await self.facade.iam.get_user_mfa_devices(name)
        if devices is None:
            return None
        return bool(devices) and not any(device['SerialNumber'].startswith('arn:') for device in devices)
