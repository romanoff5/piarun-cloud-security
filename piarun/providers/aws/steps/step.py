"""One step that joins services, and how steps run."""
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from piarun.providers.aws.steps.scan_data import ScanData


@dataclass(frozen=True)
class Step:
    """name: short, lower case, with hyphens. needs: services without which the step does not run."""

    name: str
    needs: tuple[str, ...]
    run: Callable[[ScanData], None]


def run_steps(data: ScanData, steps: Iterable[Step]) -> None:
    """Run the steps in this order. The error of a step is for the caller."""
    for step in steps:
        if all(service in data.selected for service in step.needs):
            step.run(data)
