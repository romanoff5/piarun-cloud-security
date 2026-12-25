"""Paths that no PCI audit tool may read: the exclusions of AGENTS.md and their only exception."""
import fnmatch


# AGENTS.md excludes these from reading. They are compared by blob ID only and count no lines.
UNREAD = ('.env*', '*.pem', '*.key', 'id_rsa*', 'secrets.*', '*.pcap*', '*.har', '*.log', '*.sqlite*', '*.db')
UNREAD_FOLDERS = {'wordlists', 'node_modules', '.git', 'dist', 'build'}
# The only exception of AGENTS.md: source code whose name looks like a secret. Each file is named by its full path after a
# person has checked that it is code. A pattern here would defeat the exclusion.
READABLE_SOURCE = frozenset({'ScoutSuite/providers/aws/resources/secretsmanager/secrets.py'})


def unread(path):
    """Whether the content of a repository path is off limits. Names are compared without regard to case."""
    if path in READABLE_SOURCE:
        return False
    *folders, name = path.split('/')
    return bool(UNREAD_FOLDERS & {folder.lower() for folder in folders}) or any(
        fnmatch.fnmatchcase(name.lower(), pattern) for pattern in UNREAD)
