"""The text of user data as EC2 returns it."""
import base64
import binascii
import re
import zlib

GZIP_MARK = b'\x1f\x8b'
GZIP_FORMAT = 16 + zlib.MAX_WBITS  # How zlib is told to expect the header and the checksum of gzip.


def _first_stream(content):
    """The first compressed stream. Bytes after it are ignored, but a stream without its end is an error."""
    stream = zlib.decompressobj(GZIP_FORMAT)
    found = stream.decompress(content)
    if not stream.eof:
        raise EOFError('The compressed user data is cut off')
    return found


def text_of(value: str) -> str:
    """Decode user data from Base64. Compressed data that is broken is an error."""
    digits = re.sub('[^A-Za-z0-9+/=]', '', value)  # Line breaks would make the count for the padding wrong.
    content = base64.b64decode(digits + '=' * (-len(digits) % 4))
    if content.startswith(GZIP_MARK):
        return _first_stream(content).decode('utf-8')
    try:
        # Some tools encode twice. A tolerant decoder would drop characters of a plain script here.
        content = base64.b64decode(content, validate=True)
    except binascii.Error:
        pass  # It was encoded once.
    try:
        return content.decode('utf-8')
    except UnicodeDecodeError:
        return content.decode('latin-1')
