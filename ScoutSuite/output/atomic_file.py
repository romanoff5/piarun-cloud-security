"""Files of a report appear completely or not at all."""
import contextlib
import os
import uuid


@contextlib.contextmanager
def replacing(path):
    """Give the path of a new file beside `path`, which takes its place when the block ends without an error.

    After an error, `path` is as it was, the new file is gone, and the error goes on to the caller. The new file is in the same
    folder, because only a move within one file system is atomic.
    """
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temporary = f'{path}.{uuid.uuid4().hex}.tmp'
    try:
        yield temporary
        with open(temporary, 'r+b') as written:
            os.fsync(written.fileno())
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(temporary)
        raise


def write_text(path, text):
    """Replace a text file and check that everything was written."""
    content = text.encode('utf-8')
    with replacing(path) as temporary:
        with open(temporary, 'wb') as output:
            output.write(content)
        if os.path.getsize(temporary) != len(content):
            raise OSError(f'{path} was not written completely')
