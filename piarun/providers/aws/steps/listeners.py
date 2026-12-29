"""Which listeners of a load balancer or a database the rules of a security group reach."""
import re

BY_UDP = {'UDP': ('UDP',), 'QUIC': ('UDP',), 'TCP_UDP': ('TCP', 'UDP'), 'TCP_QUIC': ('TCP', 'UDP')}
EVERY_PORT = 'N/A'  # What older reports have for all ports.


def listeners_of(balancer):
    """[(port, transports)] of a load balancer. A listener without a protocol counts as TCP, which most have."""
    return [(str(port), BY_UDP.get((listener or {}).get('Protocol'), ('TCP',)))
            for port, listener in balancer['listeners'].items()]


def reached(protocol, port, listeners):
    """The ports of the listeners that a rule lets traffic in to. protocol and port: as the rule of a group has them."""
    ends = (0, 65535) if port == EVERY_PORT else _ends(port)
    if ends is None:
        return []
    return [listener for listener, transports in listeners
            if protocol in ('ALL', *transports) and ends[0] <= int(listener) <= ends[1]]


def _ends(port):
    """The first and the last port of a rule, both of them open. None if the text is no port, such as an ICMP type."""
    found = re.fullmatch(r'(\d+)(?:-(\d+))?', port)
    return found and (int(found[1]), int(found[2] or found[1]))
