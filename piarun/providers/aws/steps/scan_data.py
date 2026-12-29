"""What the steps work with."""
from collections.abc import Collection
from dataclasses import dataclass, field

from piarun.providers.aws.resources.ec2.cidr_names import CidrNames


@dataclass
class ScanData:
    """The collected services of one account, and what the steps found out besides them.

    services: {service: its data}. The steps write into it. A service that was not selected is empty.
    selected: names of the services of this scan
    regions_limited: whether the user chose Regions. None for a saved report.
    network_names: None if the user gave no file with names
    group_places, subnet_places: {ID: {'region': …, 'vpc_id': …}}
    surfaces: the addresses that can be reached from outside, by group of services
    """

    services: dict[str, dict]
    selected: Collection[str]
    account_id: str | None
    regions_limited: bool | None = None
    network_names: CidrNames | None = None
    group_places: dict[str, dict] = field(default_factory=dict, init=False)
    subnet_places: dict[str, dict] = field(default_factory=dict, init=False)
    surfaces: dict[str, dict] = field(default_factory=dict, init=False)
