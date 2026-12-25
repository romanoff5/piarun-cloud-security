"""What a report says about single resources under one rule."""
import collections

from tests.contract.canonical import findings_of, label, status_of, step


Verdict = collections.namedtuple('Verdict', 'status level flagged unknown evidence')


def names_on(services, path):
    """Everything that names an object on the path: its parts, and names, IDs and ARNs of the objects passed."""
    names, node = set(), services
    for part in path.split('.'):
        node, _ = step(node, part)
        names.add(part)
        names.update(filter(None, (label(node, (key,)) for key in ('name', 'id', 'arn'))))
        if isinstance(node, str):
            names.add(node)
    return names


def verdict(results, rule_key):
    """The verdict of one rule: its status, and one set of names for each flagged and each unknown item.

    `evidence` is the rule's own status. The status can be "incomplete" only because another rule of the service lacks data.
    """
    service, finding = next((service, finding) for service, key, finding in findings_of(results) if key == rule_key)
    summary = finding.get('evaluation_summary') or {}
    observations = summary.get('observations') or []
    unknown = [row['resource_path'] for row in observations if row['outcome'] == 'unknown']
    named = [[names_on(results['services'], path) for path in paths] for paths in (finding.get('items') or [], unknown)]
    return Verdict(status_of(finding), finding.get('level'), *named, summary.get('assessment_status'))


def chosen(items, expected):
    """The expected names that occur in the items, and the number of items that no expected name explains."""
    found = {name for name in expected if any(name in names for names in items)}
    return found, sum(1 for names in items if not names & set(expected))
