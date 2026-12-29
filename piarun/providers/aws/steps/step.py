"""One step that joins services, and how steps run."""
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from piarun.providers.aws.gaps import record_gap, report_failure
from piarun.providers.aws.steps.scan_data import ScanData
from piarun.providers.aws.steps.walk import failure_count, reported


@dataclass(frozen=True)
class Step:
    """name: short, lower case, with hyphens. needs: services without which the step does not run."""

    name: str
    needs: tuple[str, ...]
    run: Callable[[ScanData], None]


def run_steps(data: ScanData, steps: Iterable[Step]) -> None:
    """Run the steps in this order. A step with a failure leaves one gap, and the next one runs.

    The gap is for the whole account, because a joined value can matter to the rules of several services.
    """
    for step in steps:
        if all(service in data.selected for service in step.needs):
            before = failure_count()
            _run(data, step)
            if failure_count() > before:  # Also if a module that the step calls reported it.
                record_gap('partial', 'assessment', f'StepIncomplete.{step.name}')


def _run(data, step):
    empty = [service for service in step.needs if not data.services[service]]
    if empty:
        report_failure(f'The step {step.name} did not run: there is no data of {", ".join(empty)}')
        return
    with reported(f'What is left of the step {step.name}'):
        step.run(data)
