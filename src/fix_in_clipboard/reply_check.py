"""Reply check: is a Model's reply safe to put in the clipboard?

A pure function, no I/O, and never a second request to the Provider.

The commentary detection is deliberately conservative: a false Failure costs
the user a retry, but pasted chatter costs a visible mistake. Expect the
patterns to grow from real replies; tests/test_reply_check.py holds the cases.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Union


@dataclass(frozen=True)
class Usable:
    reply: str  # exactly as received: never trimmed or edited


@dataclass(frozen=True)
class NothingToChange:
    pass


@dataclass(frozen=True)
class Unusable:
    reason: str


Outcome = Union[Usable, NothingToChange, Unusable]

QUOTE_PAIRS = {'"': '"', "'": "'", "“": "”", "„": "“", "‚": "‘", "«": "»", "»": "«", "‘": "’", "「": "」"}

_OPENERS = r"(?:sure|certainly|of course|absolutely|okay|ok|gerne|natürlich|klar|selbstverständlich)"

# A first line that only acknowledges the request, such as "Sure!".
BARE_PREAMBLE = re.compile(
    rf"^{_OPENERS}[!.,]?(?:\s*(?:here you go|here it is|bitte schön|bitteschön|hier bitte)[!.:]?)?$",
    re.IGNORECASE,
)

# A first line that announces the text, such as "Here's the corrected text:".
# Matched against the first line up to and including its first colon, so a
# one-line "Here's the corrected text: Fix me." counts too.
ANNOUNCING_PREAMBLE = re.compile(
    rf"^(?:{_OPENERS}[!.,]?\s*)?"
    r"(?:here(?:'s|’s| is| are)|below is|this is|hier (?:ist|sind|die|der|das)|anbei"
    r"|(?:the |your |der |die |das )?(?:corrected|revised|rewritten|fixed|improved|translated"
    r"|updated|edited|polished|korrigiert|überarbeitet|verbessert|übersetzt)"
    r"|(?:the |die )?(?:translation|übersetzung))"
    r".*:$",
    re.IGNORECASE,
)

# A last line that talks to the user, such as "Let me know if you need more".
SIGN_OFF = re.compile(
    r"^(?:let me know|i hope|hope (?:this|that|it)|feel free|if you (?:need|want|have|would)"
    r"|happy to help|lass(?:t)? mich wissen|lassen sie mich wissen|ich hoffe|falls du|falls sie"
    r"|wenn du (?:weitere|noch|mehr)|melde dich|sag bescheid|gib bescheid"
    r"|note:|hinweis:|anmerkung:)",
    re.IGNORECASE,
)

# How alike a line of the reply must be to the matching line of the clipboard
# text to count as the user's own (and so not commentary).
SAME_LINE_RATIO = 0.6


def check(text: str, reply: str) -> Outcome:
    stripped = reply.strip()
    original = text.strip()
    if not stripped:
        return Unusable("the reply is empty")
    if stripped == original:
        return NothingToChange()

    reason = _wrapped(original, stripped) or _commentary(original, stripped)
    if reason:
        return Unusable(reason)
    return Usable(reply)


def _wrapped(original: str, reply: str) -> str | None:
    if _fenced(reply) and not _fenced(original):
        return "the reply is wrapped in a code fence"
    if reply.startswith("<text>") and reply.endswith("</text>") and not original.startswith("<text>"):
        return "the reply is wrapped in <text> tags"
    opening = reply[0]
    closing = QUOTE_PAIRS.get(opening)
    if (
        closing
        and len(reply) >= 2
        and reply.endswith(closing)
        and not original.startswith(opening)
    ):
        return "the reply is wrapped in quotes"
    return None


def _fenced(s: str) -> bool:
    lines = s.splitlines()
    return len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```"


def _commentary(original: str, reply: str) -> str | None:
    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    text_lines = [line.strip() for line in original.splitlines() if line.strip()]
    first, last = lines[0], lines[-1]
    original_first = text_lines[0] if text_lines else ""
    announced = first.split(":", 1)[0] + ":" if ":" in first else ""
    if announced and ANNOUNCING_PREAMBLE.match(announced):
        # The user's own text may start the same way ("Here is my address: ...").
        own = original_first.split(":", 1)[0] + ":" if ":" in original_first else original_first
        if not _alike(announced, own):
            return "the reply starts with commentary"
    if len(lines) < 2:
        return None
    if BARE_PREAMBLE.match(first) and not _alike(first, original_first):
        return "the reply starts with commentary"
    if SIGN_OFF.match(last) and not _alike(last, text_lines[-1] if text_lines else ""):
        return "the reply ends with commentary"
    return None


def _alike(a: str, b: str) -> bool:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() >= SAME_LINE_RATIO
