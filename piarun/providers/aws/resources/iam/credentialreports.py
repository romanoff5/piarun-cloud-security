"""The credential report: one resource for each user and one for the root user."""
from piarun.providers.aws import AWSResources, get_non_provider_id, map_concurrently, report_failure

ROOT = '<root_account>'
NO_DATE = ('N/A', 'no_information')
USES = ('password_last_used', 'access_key_1_last_used_date', 'access_key_2_last_used_date')
DATES = (*USES, 'password_last_changed', 'access_key_1_last_rotated', 'access_key_2_last_rotated')

# How the name in the ARN of an MFA device begins. A hardware TOTP token has a serial number and no ARN.
# AWS uses `u2f` for security keys and for synced passkeys, whatever protocol they have.
DEVICE_TYPES = {'mfa': 'virtual', 'u2f': 'passkey_or_security_key'}


def _device_type(serial_number):
    if not serial_number.startswith('arn:'):
        return 'hardware_totp_token'
    return DEVICE_TYPES.get(serial_number.split(':', 5)[-1].split('/')[0], 'unknown')


def _is_enabled_for_root(device):
    return bool(device.get('EnableDate')) and device['User']['Arn'].endswith(':root')


class CredentialReports(AWSResources):
    async def fetch_all(self):
        self.update(await map_concurrently(self._parse_credential_reports, await self.facade.iam.get_credential_reports()))

    async def _parse_credential_reports(self, row):
        dates = {name: None if row.get(name) in NO_DATE else row.get(name) for name in DATES}
        hardware, types = await self._mfa_of(row)
        report = {
            **row, **dates, 'id': get_non_provider_id(row['user']), 'name': row['user'], 'partition': self.facade.partition,
            'last_used': max((dates[name] for name in USES if dates[name]), default=None),
            'mfa_active_hardware': hardware, **({'mfa_device_types': types} if types else {})}
        return report['id'], report

    async def _mfa_of(self, row):
        """(whether it is hardware, or None if that is unknown; the types of the devices, for a user)"""
        if row.get('mfa_active') != 'true':
            return False, None
        try:
            return await (self._mfa_of_root() if row['user'] == ROOT else self._mfa_of_user(row['user']))
        except Exception as error:
            report_failure(f'The MFA devices of {row["user"]} cannot be used: {type(error).__name__}: {error}')
            return None, None

    async def _mfa_of_root(self):
        """AWS does not list the devices of the root user. What no virtual device explains is hardware."""
        devices = await self.facade.iam.get_virtual_mfa_devices()
        return None if devices is None else not any(_is_enabled_for_root(device) for device in devices), None

    async def _mfa_of_user(self, name):
        """As Security Hub does for the root user: passkeys and security keys count as hardware, and one virtual device spoils it.

        So True is no proof of a physical key: a synced passkey is kept by a password manager, and AWS does not tell them apart here.
        """
        devices = await self.facade.iam.get_user_mfa_devices(name)
        if devices is None:
            return None, None
        types = sorted({_device_type(device['SerialNumber']) for device in devices})
        if 'unknown' in types and 'virtual' not in types:
            return None, types
        return bool(types) and 'virtual' not in types, types
