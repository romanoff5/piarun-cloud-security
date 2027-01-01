"""The commit that the ratchets compare with in a run that is started by hand (ticket 131).

Tests may not start Git. The ticket has the evidence from a disposable clone.
"""
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / '.github/workflows/offline.yml'


def by_hand():
    """(how the base of a branch is found, what happens for a commit that main already has)"""
    text = WORKFLOW.read_text(encoding='utf-8').split('if [[ -z "$BASE"', 1)[1]
    return text.split('git fetch --quiet --depth=1 origin "$BASE"', 1)[0].split('if [[ "$BASE" == "$GITHUB_SHA" ]]')


def test_a_branch_is_compared_with_the_commit_where_it_left_main():
    branch, _ = by_hand()
    assert 'origin refs/heads/main "$GITHUB_SHA"' in branch
    assert 'BASE=$(git -C "$commits" merge-base FETCH_HEAD "$GITHUB_SHA")' in branch
    assert 'rev-parse' not in branch


def test_a_commit_of_main_is_not_compared_with_itself_and_the_run_says_what_it_misses():
    _, on_main = by_hand()
    assert 'BASE=$(git -C "$commits" rev-parse "$GITHUB_SHA^")' in on_main and '::notice::' in on_main
