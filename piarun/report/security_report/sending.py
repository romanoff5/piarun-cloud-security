"""The explicit transfer of one checked file. Nothing calls it but the command that a person starts."""
from __future__ import annotations

import http.client
import re
import ssl

from piarun.report.security_report.connection import connect
from piarun.report.security_report.destination import Destination
from piarun.report.security_report.problems import NotSent, Unconfirmed
from piarun.report.security_report.receipt import LIMITS, Receipt, read_answer
from piarun.report.security_report.submission import Submission


# With TLS 1.3 a server refuses the certificate of a client after the client has finished its part. No application has seen the
# request then.
OF_THE_CERTIFICATE = re.compile(r'ALERT.*(?:CERTIFICATE|UNKNOWN_CA|ACCESS_DENIED|HANDSHAKE_FAILURE)')


def _exchange(connection: http.client.HTTPSConnection, target: Destination,
              submission: Submission) -> http.client.HTTPResponse:
    connection.putrequest('POST', target.path, skip_accept_encoding=True)
    for name, value in (('Content-Type', 'application/json'), ('Content-Length', str(len(submission.content))),
                        ('Idempotency-Key', submission.batch_id), ('Accept', 'application/json'), ('Connection', 'close')):
        connection.putheader(name, value)
    try:
        connection.endheaders(submission.content)
    except (ConnectionError, ssl.SSLEOFError, ssl.SSLZeroReturnError):
        pass  # The server may have refused the file before all of it was sent. Then there is an answer to read.
    return connection.getresponse()


def send(submission: Submission, target: Destination, context: ssl.SSLContext) -> Receipt:
    """Send exactly these bytes once. A second call with them is safe, because the batch ID is the idempotency key.

    Raises NotSent, Refused, or Unconfirmed if the outcome is unknown. It never tries again by itself.
    """
    link = connect(target, context)
    try:
        response = _exchange(link.http(target, context), target, submission)
        content = response.read(LIMITS.size + 1)
    except ssl.SSLError as error:
        if OF_THE_CERTIFICATE.search(error.reason or ''):
            raise NotSent('The server does not accept the client certificate') from None
        raise Unconfirmed('The TLS connection broke during the transfer') from None
    except TimeoutError:
        raise Unconfirmed('The server did not answer in time') from None
    except KeyboardInterrupt:
        raise Unconfirmed('The transfer was interrupted') from None
    except (OSError, http.client.HTTPException):
        raise Unconfirmed('The connection broke before there was a complete answer') from None
    finally:
        link.stream.close()
    return read_answer(response.status, response.headers, content, submission, target.assessment)
