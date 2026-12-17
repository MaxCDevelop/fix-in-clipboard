"""The Original store: a stack of (original, reply) entries, newest on top.

It lives in one file under $XDG_RUNTIME_DIR, a per-user tmpfs the system
empties at logout, so Originals never outlast the login session. The file is
readable only by the user.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

FILE_NAME = "originals.json"


@dataclass(frozen=True)
class Entry:
    original: str
    reply: str


class OriginalStore:
    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._path = directory / FILE_NAME

    def newest(self) -> Entry | None:
        entries = self._load()
        return entries[-1] if entries else None

    def push(self, original: str, reply: str) -> None:
        self._save([*self._load(), Entry(original, reply)])

    def pop(self) -> None:
        self._save(self._load()[:-1])

    def clear(self) -> None:
        self._path.unlink(missing_ok=True)

    def _load(self) -> list[Entry]:
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return [Entry(str(e["original"]), str(e["reply"])) for e in data]
        except FileNotFoundError:
            return []
        except (OSError, ValueError, KeyError, TypeError):
            # A damaged store can't be trusted to put back the right text.
            return []

    def _save(self, entries: list[Entry]) -> None:
        if not entries:
            self.clear()
            return
        ensure_private_dir(self._directory)
        data = json.dumps([{"original": e.original, "reply": e.reply} for e in entries])
        tmp = self._path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, self._path)


def ensure_private_dir(directory: Path) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
