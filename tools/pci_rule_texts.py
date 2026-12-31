"""Find rule texts that were copied from the original project, and conditions that equal the inherited ones (PCI-06).

Titles, rationales and remediations of the AWS rules are compared with those of all upstream rules of every provider. An equal
sentence counts, and so do six equal words in a row. A name of several words counts as one word, because nobody can say
it in another way. docs/pci/PCI-06/inherited-rules.json names the files that still have such texts, and why. It also names
each file with an address of the AWS documentation that an upstream rule has too: a page about a fact has only one address.

It prints names of files only. --details prints the equal words: that is for the checker and not for whoever writes the texts.
Passing proves nothing by itself. The rules are in .scratch/pci-06/spec.md, "How texts and conditions are written".
"""
import argparse
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import pci_git  # noqa: E402
from tools.pci_exclusions import unread  # noqa: E402
from tools.pci_provenance import UPSTREAM  # noqa: E402

RECORD = ROOT / 'docs/pci/PCI-06/inherited-rules.json'
RULE_FILE = re.compile(r'(?:ScoutSuite|piarun)/providers/([^/]+)/rules/(findings|conditions|filters|rulesets)/[^/]+\.json')
TEXTS = ('description', 'rationale', 'remediation')
ROW, SHORTEST = 6, 3  # Words in a row that count as copied, and words that an equal sentence has at least.
AWS_PAGE = re.compile(r'https://docs\.aws\.amazon\.com/[^\s"<>#]*')
NOT_TEXT = re.compile(r'https?://\S+|<[^>]*>')
SENTENCE_END = re.compile(r'(?<=[.!?:;])\s+|\n+|\0')
WORD = re.compile(r"\w[\w'’./:*-]*\w|\w")
EQUAL, IN_A_ROW = 'equal sentence', 'words in a row'


def sentences(text):
    """The words of each sentence, as they are written. A tag that starts a new line ends a sentence."""
    text = re.sub(r'</?(?:p|li|ul|ol|br|h\d|div)\b[^>]*>', '\0', text, flags=re.IGNORECASE)
    parts = SENTENCE_END.split(html.unescape(NOT_TEXT.sub(' ', text)))
    return [words for words in (WORD.findall(part) for part in parts) if words]


def _is_name(word):
    return not word[0].islower()


def with_names_as_one(words):
    """Lower case, and each run of capitalised words is one word. In a Title With Capitals Everywhere nobody can see names."""
    if all(_is_name(word) for word in words if len(word) > 3):
        return tuple(word.lower() for word in words)
    joined = []
    for number, word in enumerate(words):
        if number > 1 and _is_name(word) and _is_name(words[number - 1]):
            joined[-1] += ' ' + word.lower()
        else:
            joined.append(word.lower())
    return tuple(joined)


def _rows(words):
    return {words[start:start + ROW] for start in range(len(words) - ROW + 1)}


class Corpus:
    """Everything that the original project says in its rules."""

    def __init__(self, texts):
        self.sentences, self.rows = set(), set()
        for words in (words for text in texts for words in sentences(text)):
            self.sentences.add(tuple(word.lower() for word in words))
            self.rows |= _rows(with_names_as_one(words))

    def copied(self, text):
        """{(kind, words)} of a text that the corpus has, too."""
        found = set()
        for words in sentences(text):
            plain = tuple(word.lower() for word in words)
            if len(plain) >= SHORTEST and plain in self.sentences:
                found.add((EQUAL, plain))
            found |= {(IN_A_ROW, row) for row in _rows(with_names_as_one(words)) & self.rows}
        return found


def texts_of(content):
    """The texts of a rule file, or of a ruleset, whose arguments can be titles."""
    entries = [entry for entries in content.get('rules', {}).values() for entry in entries]
    arguments = [value for entry in entries for value in entry.get('args') or () if isinstance(value, str)]
    return [content[name] for name in (*TEXTS, 'about') if isinstance(content.get(name), str)] + arguments


def _asked(condition, item):
    """A condition in one form: paths from the item, one expected value without a list, and groups in a fixed order."""
    if condition and condition[0] in ('and', 'or', 'not'):
        parts = [_asked(part, item) for part in condition[1:]]
        return parts[0] if len(parts) == 1 and condition[0] != 'not' else [condition[0], *sorted(parts, key=json.dumps)]
    path, *rest = condition
    if isinstance(path, str) and item:
        path = (path + '.').replace(item + '.', 'this.', 1) if (path + '.').startswith(item + '.') else path
        path = path.rstrip('.').removeprefix('this.') or 'this'
    return [path, *(value[0] if isinstance(value, list) and len(value) == 1 else value for value in rest)]


def question_of(content):
    """What a file asks, whatever the layout, the order and the form of its paths are."""
    return json.dumps([content.get('path'), _asked(content['conditions'], content.get('path'))]) if content.get('conditions') else None


def rule_files(commit):
    """{path: content} of the rule files of every provider."""
    blobs = {path: blob for path, blob in pci_git.tree(commit).items() if RULE_FILE.fullmatch(path) and not unread(path)}
    contents = pci_git.read_blobs(blobs.values())
    return {path: json.loads(contents[blob]) for path, blob in blobs.items()}


def own_files():
    """{path: content} of the AWS rule files in the working folder."""
    paths = (path.relative_to(ROOT).as_posix() for path in (ROOT / 'piarun/providers/aws/rules').rglob('*.json'))
    return {path: json.loads((ROOT / path).read_text(encoding='utf-8')) for path in sorted(paths) if RULE_FILE.fullmatch(path)}


def _pages(content):
    return set(AWS_PAGE.findall(json.dumps(content)))


def compare(upstream, own):
    """({path: copied}, {path: inherited files with the same conditions}, {path: addresses that upstream rules have, too})"""
    corpus = Corpus(text for content in upstream.values() for text in texts_of(content))
    asked = {}
    for path, content in upstream.items():
        asked.setdefault(question_of(content), []).append(path)
    texts = {path: set().union(*map(corpus.copied, texts_of(content))) for path, content in own.items()}
    questions = {path: asked.get(question_of(content)) for path, content in own.items() if question_of(content)}
    known = set().union(*map(_pages, upstream.values()))
    return tuple({path: found for path, found in part.items() if found}
                 for part in (texts, questions, {path: _pages(content) & known for path, content in own.items()}))


def _former(path):
    """Where the file was before ticket 38 moved the AWS rules."""
    return path.replace('piarun/', 'ScoutSuite/', 1)


def problems(found_files, record, inherited):
    """The record has to name exactly the files that were found, each with a reason. An own file can only share addresses."""
    found = [f'{path}: this file does not come from the original project' for part in ('texts', 'conditions')
             for path in record[part] if _former(path) not in inherited]
    for part, paths in found_files.items():
        known = record[part]
        found += [f'{path}: {part}: too close to the original project' for path in paths if path not in known]
        found += [f'{path}: {part}: not close any more, so remove it from the record' for path in known if path not in paths]
        found += [f'{path}: {part}: the record needs a reason' for path, reason in known.items() if not reason]
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--details', action='store_true', help='print the equal words, for the checker only')
    options = parser.parse_args()
    upstream = rule_files(UPSTREAM)
    texts, conditions, addresses = compare(upstream, own_files())
    if options.details:
        for path, found in texts.items():
            print(path, *(f'  {kind}: {" ".join(words)}' for kind, words in sorted(found)), sep='\n')
    found = problems({'texts': texts, 'conditions': conditions, 'addresses': addresses},
                     json.loads(RECORD.read_text(encoding='utf-8')), upstream)
    print(*found, f'Rule texts: {len(texts)} files with copied texts, {len(conditions)} with inherited conditions, '
          f'{len(addresses)} with shared addresses, {len(found)} problems', sep='\n')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
