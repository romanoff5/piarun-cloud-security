"""Time and memory of the model with 100,000 resources and items: python -B -m tests.contract.measure_model [NUMBER]"""
import sys
import time
import tracemalloc

from piarun.model import Inventory, Outcome, Results, Run
from tests.contract.model_samples import ACCOUNT, bucket, finding


def build(number):
    resources = [bucket(f'bucket-{index:07}', versioning=index % 10 > 0, region='eu-west-1', owner='synthetic')
                 for index in range(number)]
    outcomes = [Outcome.SECURE if index % 10 else Outcome.INSECURE for index in range(number)]
    return Results(ACCOUNT, Run('', '1', 'default'), ('s3',), Inventory(tuple(resources)), (finding(*outcomes),))


def measure(number):
    """(seconds to build, seconds for status and numbers, MiB kept, MiB at most). Memory is measured in a second run."""
    start = time.perf_counter()
    found = build(number).findings[0]
    built = time.perf_counter()
    assert found.status.value == 'flagged' and found.numbers.checked == number
    read = time.perf_counter()
    tracemalloc.start()
    kept = build(number)
    memory = [size / 2 ** 20 for size in tracemalloc.get_traced_memory()]
    tracemalloc.stop()
    assert len(kept.inventory.resources) == number
    return built - start, read - built, *memory


if __name__ == '__main__':
    size = int(sys.argv[1]) if sys.argv[1:] else 100_000
    print('{} resources and items: build {:.1f} s, status and numbers {:.2f} s, {:.0f} MiB kept, {:.0f} MiB at most'.format(
        size, *measure(size)))
