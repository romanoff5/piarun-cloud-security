"""One TLS connection with an end: a total time and a total size, whatever the other side does."""
from __future__ import annotations

import http.client
import io
import socket
import ssl
import time

from piarun.report.security_report.destination import Destination
from piarun.report.security_report.problems import NotSent


TO_CONNECT, FOR_A_STEP, IN_ALL = 10.0, 30.0, 300.0  # Seconds.
LARGEST_ANSWER = 64 * 1024  # Bytes with all headers. A receipt has about 300.
PIECE = 64 * 1024


class _Answer(io.RawIOBase):
    """The bytes of the answer, up to the largest size."""

    def __init__(self, link: Link) -> None:
        super().__init__()
        self.link, self.allowed = link, LARGEST_ANSWER

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: memoryview) -> int:  # type: ignore[override]
        if self.allowed <= 0:
            raise http.client.HTTPException('The answer is too long')
        self.link.wait_at_most()
        number = self.link.stream.recv_into(memoryview(buffer)[:self.allowed])
        self.allowed -= number
        return number


class Link:
    """What http.client needs of a socket. Many short waits cannot add up to more than the time that is left."""

    def __init__(self, stream: socket.socket, end: float) -> None:
        self.stream, self.end = stream, end

    def wait_at_most(self) -> None:
        left = self.end - time.monotonic()
        if left <= 0:
            raise TimeoutError
        self.stream.settimeout(min(left, FOR_A_STEP))

    def sendall(self, data: bytes) -> None:
        view = memoryview(data)
        for start in range(0, len(view), PIECE):
            self.wait_at_most()
            self.stream.sendall(view[start:start + PIECE])

    def makefile(self, mode: str) -> io.BufferedReader:
        return io.BufferedReader(_Answer(self))

    def close(self) -> None:
        """http.client calls this before it reads the answer. The owner of the link closes the stream."""

    def http(self, target: Destination, context: ssl.SSLContext) -> http.client.HTTPSConnection:
        """http.client uses no proxy, follows no redirect and keeps no cookie."""
        connection = http.client.HTTPSConnection(target.host, target.port, context=context)
        connection.auto_open = 0  # A closed connection is an error and not a reason to open another one.
        connection.sock = self  # type: ignore[assignment]
        return connection


def _handshake(target: Destination, context: ssl.SSLContext, end: float) -> ssl.SSLSocket:
    plain = socket.create_connection((target.host, target.port), timeout=TO_CONNECT)
    try:
        plain.settimeout(max(0.001, min(FOR_A_STEP, end - time.monotonic())))
        return context.wrap_socket(plain, server_hostname=target.host)
    except BaseException:
        plain.close()
        raise


def connect(target: Destination, context: ssl.SSLContext) -> Link:
    """A connection to exactly this host. Raises NotSent. Nothing of the file has left this computer then."""
    end = time.monotonic() + IN_ALL
    try:
        return Link(_handshake(target, context, end), end)
    except ssl.SSLCertVerificationError as error:
        raise NotSent(f'The certificate of the server is not accepted: {error.verify_message}') from None
    except TimeoutError:
        raise NotSent('The server did not answer in time') from None
    except ssl.SSLError:
        raise NotSent('TLS failed. Check the client certificate and the TLS version of the server') from None
    except (OSError, UnicodeError):
        raise NotSent('The server cannot be reached, or it ended the connection') from None
