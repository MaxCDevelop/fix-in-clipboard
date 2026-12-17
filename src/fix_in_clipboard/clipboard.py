"""The Clipboard port: the one interface Run and Undo use to reach the clipboard.

A desktop-specific adapter (GNOME today, KDE later) implements it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Union


@dataclass(frozen=True)
class Text:
    text: str


@dataclass(frozen=True)
class Empty:
    pass


@dataclass(frozen=True)
class Image:
    pass


@dataclass(frozen=True)
class Unavailable:
    reason: str = "the clipboard is not available"


ReadResult = Union[Text, Empty, Image, Unavailable]


class Clipboard(Protocol):
    def read(self) -> ReadResult:
        """What the clipboard holds now."""
        ...

    def write(self, text: str) -> bool:
        """Replace the clipboard text. True once the text is safely in the clipboard."""
        ...
