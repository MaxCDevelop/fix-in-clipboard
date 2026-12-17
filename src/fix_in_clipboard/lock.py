"""One Run or Undo at a time, per user.

An advisory flock on a file under $XDG_RUNTIME_DIR. The kernel drops it when
the process ends, however it ends, so a killed process never leaves a stale
lock behind.
"""

from __future__ import annotations

import fcntl
import os
from pathlib import Path

from fix_in_clipboard.originals import ensure_private_dir

FILE_NAME = "lock"


class Lock:
    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._fd: int | None = None

    def acquire(self) -> bool:
        """Take the lock without waiting. False if another process holds it."""
        ensure_private_dir(self._directory)
        fd = os.open(self._directory / FILE_NAME, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def release(self) -> None:
        if self._fd is not None:
            os.close(self._fd)  # closing the descriptor drops the flock
            self._fd = None
