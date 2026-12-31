"""Atomic, exclusive local artifact writes shared by inherited helpers."""
import os
from pathlib import Path
import tempfile


def write_new(path,data):
    target=Path(path)
    if not isinstance(data,bytes):raise TypeError('bytes required')
    if not target.parent.is_dir():raise FileNotFoundError(f'parent directory does not exist: {target.parent}')
    fd,temporary=tempfile.mkstemp(prefix='.bw-artifact-',dir=target.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        # Linking is atomic and refuses an existing target, including symlinks.
        os.link(temporary,target)
        # Persist the new directory entry, not just the file bytes.
        try:
            dir_fd=os.open(target.parent,os.O_RDONLY)
            try:os.fsync(dir_fd)
            finally:os.close(dir_fd)
        except OSError:
            pass  # directory fsync is unavailable on some platforms
    finally:
        if os.path.exists(temporary):os.unlink(temporary)
