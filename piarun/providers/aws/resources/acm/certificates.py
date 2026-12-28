"""The ACM certificates of a Region."""
from piarun.providers.aws.resources.acm.certificate_fields import CertificateFields


class Certificates(CertificateFields):
    async def fetch_all(self):
        await self._keep(self.facade.acm.get_certificates(self.region), self._parse_certificate)
