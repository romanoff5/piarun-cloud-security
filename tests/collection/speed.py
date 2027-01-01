"""How long collection takes if AWS needs the same time for each request, and how many requests run at once.

    python -B -m tests.collection.speed     # the numbers for docs/pci/PCI-02/BUDGETS.md
"""
import threading
import time

from tests.collection import record
from tests.collection.account import GeneratedAccount


DELAY = 0.05  # Seconds. AWS often needs about this long; a fixed time makes two versions of the collector comparable.
AT_ONCE = 10  # The scanner's default for requests at the same time.
SECONDS = 25  # About three times the measured time, because the runners of the CI are slower and busy.
ATTEMPTS = 3  # Other work on the computer only adds time. A slower collector is over the limit each time.


class SlowAccount(GeneratedAccount):
    """Needs a fixed time for each request and notes how many run at the same time."""

    def __init__(self):
        super().__init__()
        self._count, self.running, self.most, self.started, self.ended = threading.Lock(), 0, 0, None, None

    def answer(self, model, operation, parameters):
        with self._count:
            self.running += 1
            self.most = max(self.most, self.running)
            self.started = self.started or time.perf_counter()
        time.sleep(DELAY)
        try:
            return super().answer(model, operation, parameters)
        finally:
            with self._count:
                self.running -= 1
                self.ended = time.perf_counter()


def measure():
    """All services of the record in one scan, from the first request to the last answer."""
    account = SlowAccount()
    record.scan(list(record.SERVICES), account)
    seconds, requests = account.ended - account.started, sum(account.requests.values())
    return {'requests': requests, 'seconds': round(seconds, 2), 'most at once': account.most,
            'average at once': round(requests * DELAY / seconds, 1)}


def measure_again_if_slow(measure_once=measure):
    """All measurements until one is within the limit. The last one decides about the time, each one about the requests."""
    measured = []
    while len(measured) < ATTEMPTS and not (measured and measured[-1]['seconds'] < SECONDS):
        measured.append(measure_once())
    return measured


if __name__ == '__main__':
    for _ in range(3):
        print(measure())
