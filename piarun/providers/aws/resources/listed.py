"""What resources from a list of a facade have in common: their fields, their ARN, and their place under an ID."""
from inspect import isawaitable

from piarun.providers.aws import AWSResources, IncompleteList, RegionResources, format_arn
from piarun.providers.aws.inventory import report_child


def picked(raw: dict, **sources: str) -> dict:
    """Only these fields, each under its new name. One that AWS left out is None."""
    return {name: raw.get(source) for name, source in sources.items()}


def renamed(raw: dict, **sources: str) -> dict:
    """All fields, and these under their new names."""
    others = {name: value for name, value in raw.items() if name not in sources.values()}
    return {**others, **picked(raw, **sources)}


class ListedResources(AWSResources):
    async def _keep(self, reading, parse):
        """Add every entry of a list that is being read."""
        await self._add_entries(await reading, parse)

    async def _add_entries(self, raw_entries, parse):
        """Add every entry, in the order of AWS.

        parse: gives ID and resource of an entry, or something to await for them. Its error is a gap and costs only this entry.
        """
        self.incomplete = self.incomplete or isinstance(raw_entries, IncompleteList)
        for raw in raw_entries:
            try:
                parsed = parse(raw)
                key, resource = await parsed if isawaitable(parsed) else parsed
                if key is None:
                    raise ValueError('AWS returned a resource without its ID')
                self[key] = resource
            except Exception as error:
                self.incomplete = True
                report_child(self.listed_as or type(self).__name__, error, getattr(self, 'region', None))


class ListedInRegion(ListedResources, RegionResources):
    def _arn(self, service: str, account: str | None, kind: str, key: str) -> str:
        """The ARN of a resource in this Region."""
        return format_arn(self.facade.partition, service, self.region, account, f'{kind}/{key}')


class ListedInVpc(ListedInRegion):
    def __init__(self, facade, region: str, vpc: str):
        super().__init__(facade, region)
        self.vpc = vpc
