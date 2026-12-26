"""The evidence of a rule: piarun goes through the inventory and counts, and the classifiers of the scanner judge.

A classifier gets the object as it was collected, because it asks for the types of the collectors and not for those of the model.
"""
import functools

from piarun.engine import EvidenceWalk
from piarun.model import Outcome
from ScoutSuite.core.evidence_report import note_checked, observation_of, summary_of
from ScoutSuite.core.rule_evidence import evidence_policy_of


ANY = 'id'  # The part of a path that stands for every name.
OUTCOMES = {outcome.value: outcome for outcome in Outcome}


class EvidenceReader:
    """context: gets the checked resources, and a gap for each unknown one."""

    def __init__(self, services, inventory, context):
        self.services, self.context, self.walk = services, context, EvidenceWalk(inventory)
        # Many rules look at the same resources, so each one is looked up and noted once.
        self._positions, self._objects = functools.cache(self._read_positions), functools.cache(self._look_up)
        self._note_checked = functools.cache(functools.partial(note_checked, context))

    def read(self, rule, items):
        """The summary for the report, or None if the rule has no evidence policy. items: paths that the rule flagged."""
        policy = evidence_policy_of(rule, items)
        if policy is None:
            return None
        found = self._objects(policy.path)

        def judge(names, _):
            path, resource = found[names]
            outcome, number = policy.classify(resource, path)
            self._note_checked(path, outcome)
            return OUTCOMES[outcome], number

        gathered = self.walk.gather(policy.path, judge)
        noted = sorted(gathered.noted, key=lambda one: self._place(policy.path, one.names))
        observations = [observation_of(policy.name, found[names][1], self.services, found[names][0], outcome.value)
                        for names, outcome in noted]
        counts = {outcome.value: number for outcome, number in gathered.numbers.items()}
        return summary_of(rule, policy.name, counts, observations, self.context)

    def _look_up(self, path):
        """{names in the model: (path in the report, what was collected there)}"""
        return {names: ('.'.join(names), self._collected(names)) for names, _ in self.walk.objects(path)}

    def _collected(self, names):
        """What was collected at these names. If nothing is there, the model is wrong: an error, and so no evidence."""
        value = self.services
        for name in names:
            value = value[name] if name in value else _with_texts(value)[name]
        return value

    def _place(self, path, names):
        """Where an object is in the order of the collection. The report has this order, and the model has its own."""
        return tuple(self._positions(names[:number])[names[number]] for number, part in enumerate(path) if part == ANY)

    def _read_positions(self, group):
        return {name: position for position, name in enumerate(_with_texts(self._collected(group)))}


def _with_texts(value):
    """A collected object with the names that it has in the report, where every name is a text."""
    return {str(name): entry for name, entry in value.items()}
