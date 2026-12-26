"""The text of user data as EC2 returns it: encoded once or twice, and compressed or not."""
import base64
import binascii
import re
import zlib

GZIP_MARK = b'\x1f\x8b'
GZIP_FORMAT = 16 + zlib.MAX_WBITS  # How zlib is told to expect the header and the checksum of gzip.
# User data has at most 16 KiB. The limits are for data that is made to fill the memory, and are never silent.
SIZE_LIMIT, STREAM_LIMIT = 16 * 1024 * 1024, 100
CONTROL = re.compile('[\x00-\x08\x0b\x0e-\x1a\x1c-\x1f\x7f-\x9f]')
WHITE_SPACE = re.compile('[ \t\n\f\r]')


def is_readable(text: str) -> bool:
    """Whether it is a text, and not a program or a text in another encoding."""
    return not CONTROL.search(text)


def text_of(value: str) -> str:
    """Decode user data. The text can be unreadable. Compressed data that is broken is an error."""
    digits = re.sub('[^A-Za-z0-9+/=]', '', value)  # Line breaks would make the count for the padding wrong.
    content = _uncompressed(base64.b64decode(digits + '=' * (-len(digits) % 4)))
    return _text(_decoded_again(content))


def _text(content):
    try:
        return content.decode('utf-8')
    except UnicodeDecodeError:
        return content.decode('latin-1')


def _first_stream(content, limit):
    """(what the first compressed stream holds, the bytes after it)"""
    stream = zlib.decompressobj(GZIP_FORMAT)
    found = stream.decompress(content, limit)
    if not stream.eof:
        raise EOFError('The compressed user data is cut off or too large')
    return found, stream.unused_data


def _uncompressed(content):
    """What all streams hold that follow each other. Other bytes after them are ignored."""
    if not content.startswith(GZIP_MARK):
        return content
    found, rest = _first_stream(content, SIZE_LIMIT)
    for _ in range(STREAM_LIMIT):
        if not rest.startswith(GZIP_MARK):
            return found
        try:
            more, rest = _first_stream(rest, max(1, SIZE_LIMIT - len(found)))
        except (zlib.error, EOFError):
            break
        found += more
    # A later stream that cannot be read stays as it is. That makes the text unreadable, so it never counts as clean.
    return found + rest


def _decoded_again(content):
    """The content of a second Base64, for tools that encode twice. Words such as `password` are Base64 only by chance."""
    try:
        second = base64.b64decode(content.translate(None, b'\r\n'), validate=True)
    except binascii.Error:
        return content
    if second.startswith(GZIP_MARK):
        return _uncompressed(second)
    text = _text(second)
    # Nearly any bytes are Latin-1, so that alone does not show that the second decoding was meant.
    meant = second and is_readable(text) and (text.encode('utf-8') == second or WHITE_SPACE.search(text))
    return second if meant else content
