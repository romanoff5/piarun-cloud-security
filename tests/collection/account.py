"""The generated AWS account, whole or with one thing wrong."""
import collections
import threading

from tests.collection import model_answers
from tests.collection.corrections import CORRECTIONS
from tests.contract.aws_account import SyntheticAccount
from tests.contract.aws_errors import error


FIXED = ('sts:GetCallerIdentity', 'ec2:DescribeRegions')  # Who asks, and which Regions are switched off, is the same in every account.


class GeneratedAccount(SyntheticAccount):
    """Answers each operation with all fields and two pages, or only with the necessary fields."""

    def __init__(self, sparse=False, refused=None, second_page_throttled=False):
        super().__init__({'ec2:DescribeRegions': {'Regions': []}})  # Every Region is switched on; the scan chooses one.
        self.sparse, self.refused, self.second_page_throttled = sparse, refused or {}, second_page_throttled
        self.pages, self._lock = collections.defaultdict(set), threading.Lock()

    def answer(self, model, operation, parameters):
        name = f'{model.service_name}:{operation}'
        page = model_answers.page_of(model, operation, parameters)
        with self._lock:  # Collectors ask from several threads.
            self.pages[name].add(page)
        if name in self.refused:
            return self._error(self.refused[name], name)
        if self.second_page_throttled and page == 2:  # The SDK has given up: its own attempts are below this level.
            return self._error(error('ThrottlingException', 400), name)
        if name in FIXED:
            return super().answer(model, operation, parameters)
        return self._generated(model, operation, name, parameters)

    def _error(self, problem, name):
        self.requests[name] += 1
        raise problem

    def _generated(self, model, operation, name, parameters):
        shapes = model.operation_model(operation)
        self.requests[name] += 1
        self._check(parameters, shapes.input_shape, 'Request ' + name)
        result = model_answers.answer(model, operation, parameters, self.sparse)
        try:
            result = CORRECTIONS.get(name, lambda answer, request: answer)(result, parameters)
        except Exception as problem:
            self.mistakes.append(f'Correction of {name}: {problem!r}')
            raise
        self._check(result, shapes.output_shape, 'Answer ' + name)
        return result

    def unread(self):
        """Operations with a second page that nobody asked for."""
        return sorted(name for name, pages in self.pages.items() if pages == {1} and name not in FIXED)
