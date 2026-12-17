"""Run and Undo: all the policy from the user stories, behind two entry points.

The CLI subcommands call these with real dependencies; tests call them with an
in-memory clipboard and a recording notifier.

Clipboard text and replies are never written to stderr or notifications.
"""

from __future__ import annotations

import shlex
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

# A failed write can't promise the clipboard is unchanged: on GNOME the
# text may already have been offered and lost (see gnome_clipboard.py).
WRITE_FAILED = "the clipboard write was not confirmed; paste to check what it holds"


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
        raise _fail("Run failed", WRITE_FAILED)

    # Originals chain only while the clipboard still holds the newest reply.
    try:
        newest = originals.newest()
        if newest is None or newest.reply != text:
            originals.clear()
        originals.push(text, outcome.reply)
    except OSError as e:
        _notify(environment, "Clipboard ready, but Undo is not available",
                f"Could not keep the Original: {e.strerror}")
        return OK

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
    # Undo needs no configuration: a broken Provider setup doesn't block it.
    runtime_dir = _runtime_dir(environment)
    with _exclusive(runtime_dir):
        return _undo_locked(environment, OriginalStore(runtime_dir))


def _undo_locked(environment: Environment, originals: OriginalStore) -> int:
    clip = _read(environment)
    newest = originals.newest()
    if newest is None or not isinstance(clip, Text) or clip.text != newest.reply:
        # The user copied something else since the newest Run: those
        # Originals no longer belong to what is in the clipboard.
        originals.clear()
        raise _refuse("Nothing to undo", "The clipboard doesn't hold the result of a Run.")

    if not environment.clipboard.write(newest.original):
        raise _fail("Undo failed", WRITE_FAILED)
    originals.pop()
    return OK


def list_config(environment: Environment, out: TextIO, gtk_problem: str | None = None) -> int:
    """Print the Prompts and the Provider with its Model. Never prints a key.

    `gtk_problem` is why the clipboard can't be reached, if it can't: a Run
    would fail, so `list` fails too and says how to fix it.
    """
    if gtk_problem is not None:
        print(f"fix-in-clipboard: setup error: {gtk_problem}", file=environment.stderr)
    cfg = _load_config_for_terminal(environment)
    if cfg is None:
        return FAILURE
    provider = cfg.provider
    print(f"Configuration: {configuration.config_path(environment.config_dir)}", file=out)
    print(f"Provider: {provider.kind} at {provider.base_url}", file=out)
    print(f"Model:    {provider.model}", file=out)
    print(f"API key:  from {provider.api_key_source}", file=out)
    print(f"Timeout: {cfg.timeout:g} s; size limit: {cfg.max_chars} characters; "
          f"success notification: {'on' if cfg.notify_on_success else 'off'}", file=out)
    print("Prompts:" if cfg.prompts else "Prompts: none", file=out)
    for name, instruction in cfg.prompts.items():
        print(f"  {name}: {instruction}", file=out)
    return OK if gtk_problem is None else FAILURE


def shortcuts(environment: Environment, out: TextIO, command: str) -> int:
    """Print the command line to bind for each Prompt and for Undo.

    `command` starts each line and must already be quoted for a command line.
    """
    cfg = _load_config_for_terminal(environment)
    if cfg is None:
        return FAILURE
    bindings = [(f"fix-in-clipboard {name}", f"{command} run {shlex.quote(name)}")
                for name in cfg.prompts]
    bindings.append(("fix-in-clipboard undo", f"{command} undo"))
    print(SHORTCUT_STEPS, file=out)
    width = max(len(name) for name, _ in bindings)
    for name, line in bindings:
        print(f"  {name:<{width}}  {line}", file=out)
    if cfg.provider.api_key_from == "env":
        print(SHORTCUT_ENV_WARNING, file=out)
    print(SHORTCUT_NOTES, file=out)
    return OK


def _load_config_for_terminal(environment: Environment) -> configuration.Config | None:
    try:
        return configuration.load(environment.config_dir, environment.env)
    except configuration.ConfigError as e:
        print(f"fix-in-clipboard: configuration error: {e}", file=environment.stderr)
        return None


SHORTCUT_STEPS = """\
Bind each command below to a GNOME custom Shortcut:

  1. Open Settings > Keyboard > View and Customise Shortcuts > Custom Shortcuts.
  2. Click "+" (Add Shortcut). Name: as below. Command: as below, exactly.
  3. Click "Set Shortcut..." and press the key combination.

Name and command:
"""

SHORTCUT_ENV_WARNING = """
Warning: the API key comes from api_key_env. Shortcuts don't read your shell's
startup files (~/.bashrc, ~/.zshrc, ~/.zshenv), so a variable set there works
in this terminal but not from a Shortcut. Use api_key_command instead (see
config.toml), or set the variable in ~/.config/environment.d/ and log out and
in again."""

SHORTCUT_NOTES = """
Nothing is changed in GNOME by this command; it only prints."""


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


def _read(environment: Environment) -> Text | Empty | Image:
    clip = environment.clipboard.read()
    if isinstance(clip, Unavailable):
        raise _fail("Clipboard unavailable", clip.reason)
    return clip


def _read_text(environment: Environment, max_chars: int) -> str:
    clip = _read(environment)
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
