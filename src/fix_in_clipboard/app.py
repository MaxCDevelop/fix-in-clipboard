"""Run and Undo: all the policy from the user stories, behind two entry points.

The CLI subcommands call these with real dependencies; tests call them with an
in-memory clipboard and a recording notifier.

Clipboard text and replies are never written to stderr or notifications.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Mapping, TextIO

from fix_in_clipboard import config as configuration
from fix_in_clipboard.clipboard import Clipboard, Empty, Image, Text, Unavailable
from fix_in_clipboard.lock import Lock
from fix_in_clipboard.notifier import Notifier
from fix_in_clipboard.originals import OriginalStore
from fix_in_clipboard.providers import GROUND_RULES, ProviderError, client_for
from fix_in_clipboard.reply_check import NothingToChange, Unusable, check

# Exit codes.
OK = 0
FAILURE = 1
REFUSED = 2


@dataclass
class Environment:
    config_dir: Path
    runtime_dir: Path | None
    env: Mapping[str, str]
    clipboard: Clipboard
    notifier: Notifier
    stderr: TextIO


class _Stop(Exception):
    """Ends a Run or Undo early: a Refusal, a Failure or "nothing to change"."""

    def __init__(self, code: int, summary: str, detail: str = "") -> None:
        super().__init__(summary)
        self.code = code
        self.summary = summary
        self.detail = detail


def _refuse(summary: str, detail: str = "") -> _Stop:
    return _Stop(REFUSED, summary, detail)


def _fail(summary: str, detail: str = "") -> _Stop:
    return _Stop(FAILURE, summary, detail)


def _notify(environment: Environment, summary: str, detail: str = "") -> None:
    try:
        environment.notifier.notify(summary, detail)
    except Exception as e:  # A notification failure never fails a Run or Undo.
        print(f"fix-in-clipboard: could not show a notification: {e}", file=environment.stderr)


def _report(environment: Environment, stop: _Stop) -> int:
    message = f"{stop.summary}: {stop.detail}" if stop.detail else stop.summary
    if stop.code != OK:
        print(f"fix-in-clipboard: {message}", file=environment.stderr)
    _notify(environment, stop.summary, stop.detail)
    return stop.code


def run(prompt_name: str, environment: Environment) -> int:
    """One Run of the named Prompt. Returns the process exit code."""
    try:
        return _run(prompt_name, environment)
    except _Stop as stop:
        return _report(environment, stop)


def _run(prompt_name: str, environment: Environment) -> int:
    cfg = _load_config(environment)
    instruction = cfg.prompts.get(prompt_name)
    if instruction is None:
        known = ", ".join(sorted(cfg.prompts)) or "none"
        raise _fail(
            "Configuration error",
            f"prompts.{prompt_name}: unknown Prompt (configured: {known})",
        )
    runtime_dir = _runtime_dir(environment)
    with _exclusive(runtime_dir):
        return _run_locked(environment, cfg, instruction, OriginalStore(runtime_dir))


def _run_locked(
    environment: Environment,
    cfg: configuration.Config,
    instruction: str,
    originals: OriginalStore,
) -> int:
    text = _read_text(environment, cfg.max_chars)

    rewrite = client_for(cfg.provider)
    try:
        reply = rewrite(instruction, GROUND_RULES, text, cfg.timeout)
    except ProviderError as e:
        raise _fail("Run failed", str(e)) from None

    outcome = check(text, reply)
    if isinstance(outcome, NothingToChange):
        raise _Stop(OK, "Nothing to change", "The clipboard text was left as it was.")
    if isinstance(outcome, Unusable):
        raise _fail("Run failed", f"unusable reply: {outcome.reason}")

    if not environment.clipboard.write(outcome.reply):
        raise _fail("Run failed", "could not write the clipboard; it was left as it was")

    # Originals chain only while the clipboard still holds the newest reply.
    newest = originals.newest()
    if newest is None or newest.reply != text:
        originals.clear()
    originals.push(text, outcome.reply)

    if cfg.notify_on_success:
        _notify(environment, "Clipboard ready", "Paste to insert the rewrite.")
    return OK


def undo(environment: Environment) -> int:
    """Put the newest Original back. Returns the process exit code."""
    try:
        return _undo(environment)
    except _Stop as stop:
        return _report(environment, stop)


def _undo(environment: Environment) -> int:
    # Undo needs no Provider, so a broken configuration doesn't block it.
    try:
        notify_on_success = configuration.load(
            environment.config_dir, environment.env
        ).notify_on_success
    except configuration.ConfigError:
        notify_on_success = False
    runtime_dir = _runtime_dir(environment)
    with _exclusive(runtime_dir):
        return _undo_locked(environment, OriginalStore(runtime_dir), notify_on_success)


def _undo_locked(
    environment: Environment, originals: OriginalStore, notify_on_success: bool
) -> int:
    clip = environment.clipboard.read()
    if isinstance(clip, Unavailable):
        raise _fail("Clipboard unavailable", clip.reason)
    newest = originals.newest()
    if newest is None or not isinstance(clip, Text) or clip.text != newest.reply:
        # The user copied something else since the newest Run: those
        # Originals no longer belong to what is in the clipboard.
        originals.clear()
        raise _refuse("Nothing to undo", "The clipboard doesn't hold the result of a Run.")

    if not environment.clipboard.write(newest.original):
        raise _fail("Undo failed", "could not write the clipboard; it was left as it was")
    originals.pop()
    if notify_on_success:
        _notify(environment, "Undone", "The clipboard holds the text from before the Run.")
    return OK


@contextmanager
def _exclusive(runtime_dir: Path) -> Iterator[None]:
    lock = Lock(runtime_dir)
    if not lock.acquire():
        raise _refuse("Refused: busy", "Another Run or Undo is still under way.")
    try:
        yield
    finally:
        lock.release()


def _runtime_dir(environment: Environment) -> Path:
    if environment.runtime_dir is None:
        raise _fail("Setup error", "XDG_RUNTIME_DIR is not set; it is needed for Undo")
    return environment.runtime_dir


def _load_config(environment: Environment) -> configuration.Config:
    try:
        return configuration.load(environment.config_dir, environment.env)
    except configuration.ConfigError as e:
        raise _fail("Configuration error", str(e)) from None


def _read_text(environment: Environment, max_chars: int) -> str:
    clip = environment.clipboard.read()
    if isinstance(clip, Unavailable):
        raise _fail("Clipboard unavailable", clip.reason)
    if isinstance(clip, Image):
        raise _refuse("Refused: the clipboard holds an image", "Copy text and try again.")
    if isinstance(clip, Empty) or not clip.text:
        raise _refuse("Refused: the clipboard is empty", "Copy text and try again.")
    assert isinstance(clip, Text)
    if len(clip.text) > max_chars:
        raise _refuse(
            "Refused: the clipboard text is too long",
            f"{len(clip.text)} characters; the limit is {max_chars} (max_chars).",
        )
    return clip.text
