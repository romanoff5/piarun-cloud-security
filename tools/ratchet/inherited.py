"""Count the lines of production files that come from the audited upstream revision, and compare the numbers."""
import collections
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools import pci_git
from tools.pci_exclusions import unread
from tools.pci_provenance import (
    BINARY, GENERATED, THIRD_PARTY, UPSTREAM, WORKERS, assessed_as, listed, normal_form, phase_of, source_lines)

PRODUCTION = ('ScoutSuite', 'scout.py')


def is_counted(path):
    """Production files that somebody wrote for this product or for its upstream, and that may be read."""
    return (path.split('/')[0] in PRODUCTION and not path.endswith(BINARY) and not unread(path)
            and not listed(path, THIRD_PARTY) and not listed(path, GENERATED))


def by_phase(lines):
    """{phase that replaces the file: lines} from {path: lines}."""
    phases = collections.Counter()
    for path, number in lines.items():
        phases[phase_of(path, assessed_as(path)[0])] += number
    return phases


class Upstream:
    """The audited revision, and the counts of files in other trees."""

    def __init__(self, environment):
        self.environment = environment
        self.files = {path: blob for path, blob in pci_git.tree(UPSTREAM).items()
                      if not unread(path) and not path.endswith(BINARY)}
        self.blobs = pci_git.read_blobs(self.files.values())
        self.forms = {(Path(path).suffix, normal_form(path, self.blobs[blob])) for path, blob in self.files.items()}

    def is_whole(self, path, blob, raw):
        """Whether the file is an upstream file, apart from its name or formatting."""
        if blob in self.blobs:
            return bool(raw.strip()) or self.files.get(path) == blob
        form = normal_form(path, raw)
        if path in self.files:
            return form == normal_form(path, self.blobs[self.files[path]])
        return len(source_lines(raw)) > 3 and (Path(path).suffix, form) in self.forms

    def count(self, commit, paths):
        """{path: lines} for the files of a commit. Each number depends on this file and on the upstream revision only."""
        present = pci_git.tree(commit, env=self.environment)
        blobs = {path: present[path] for path in paths if path in present}
        content = pci_git.read_blobs(blobs.values(), env=self.environment) if blobs else {}
        whole = {path: len(source_lines(content[blob])) for path, blob in blobs.items()
                 if self.is_whole(path, blob, content[blob])}
        others = [path for path in blobs if path not in whole]
        if not others:
            return whole
        (old, new), environment = pci_git.comparable_history(UPSTREAM, commit, self.environment)
        with ThreadPoolExecutor(WORKERS) as pool:
            found = pool.map(lambda path: pci_git.blame(old, new, path, environment)[0], others)
            return {**whole, **dict(zip(others, found))}


def expected(recorded, removed, added):
    """The numbers of a commit, from the recorded ones of an earlier commit and the counts of the files that changed."""
    phases = collections.Counter(recorded)
    phases.subtract(by_phase(removed))
    phases.update(by_phase(added))
    return {phase: number for phase, number in phases.items() if number}


def problems(recorded, counted, before):
    """Messages for each phase. recorded: the numbers to check; before: those of the earlier commit, or None."""
    found = []
    for phase in sorted({*recorded, *counted, *(before or {})}):
        now, real = recorded.get(phase, 0), counted.get(phase, 0)
        if real > now:
            found.append(f'{phase}: {real} inherited lines, allowed {now}')
        elif real < now:
            found.append(f'{phase}: {real} inherited lines, recorded {now}. Run "update"')
        if before is not None and now > before.get(phase, 0):
            found.append(f'{phase}: the recorded number was raised from {before.get(phase, 0)} to {now}')
    return found
