"""Command line: the subcommands a GNOME Shortcut (or the user, for setup) starts."""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import sys
from pathlib import Path
from typing import Sequence

from fix_in_clipboard import app
from fix_in_clipboard.clipboard import Unavailable


def config_dir(env: dict[str, str]) -> Path:
    base = env.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "fix-in-clipboard"


def runtime_dir(env: dict[str, str]) -> Path | None:
    base = env.get("XDG_RUNTIME_DIR")
    return Path(base) / "fix-in-clipboard" if base else None


def environment() -> app.Environment:
    from fix_in_clipboard.gnome_clipboard import GnomeClipboard
    from fix_in_clipboard.notifier import DesktopNotifier

    env = dict(os.environ)
    return app.Environment(
        config_dir=config_dir(env),
        runtime_dir=runtime_dir(env),
        env=env,
        clipboard=GnomeClipboard(),
        notifier=DesktopNotifier(),
        stderr=sys.stderr,
    )


def terminal_environment() -> app.Environment:
    """For `list` and `shortcuts`: no clipboard and no GTK; errors go to the terminal."""
    env = dict(os.environ)
    return app.Environment(
        config_dir=config_dir(env),
        runtime_dir=runtime_dir(env),
        env=env,
        clipboard=_NoClipboard(),
        notifier=_NoNotifier(),
        stderr=sys.stderr,
    )


class _NoClipboard:
    def read(self) -> Unavailable:
        return Unavailable("not used by this command")

    def write(self, text: str) -> bool:
        return False


class _NoNotifier:
    def notify(self, summary: str, body: str = "") -> None:
        pass


def executable() -> str:
    """This command as an absolute, quoted command line: Shortcuts don't search ~/.local/bin."""
    found = shutil.which("fix-in-clipboard")
    if found:
        return shlex.quote(str(Path(found).resolve()))
    script = Path(sys.argv[0])
    if script.name == "__main__.py":
        return f"{shlex.quote(sys.executable)} -m fix_in_clipboard"
    return shlex.quote(str(script.resolve()))


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="fix-in-clipboard",
        description="Replace the clipboard text with an LLM's rewrite of it.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="rewrite the clipboard text with a Prompt (bind to a Shortcut)")
    run.add_argument("prompt", help="name of the Prompt, as in [prompts.<name>]")
    sub.add_parser("undo", help="put back the text from before the newest Run (bind to a Shortcut)")
    sub.add_parser("list", help="show the Prompts and the Provider with its Model")
    sub.add_parser("shortcuts", help="print the command lines to bind to GNOME Shortcuts")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command in ("run", "undo"):
        env = environment()
        try:
            if args.command == "run":
                return app.run(args.prompt, env)
            return app.undo(env)
        except Exception as e:
            # Started from a Shortcut there is no terminal: say so on screen.
            # Only the error's type: its message could quote clipboard text.
            summary = f"fix-in-clipboard {args.command}: unexpected error ({type(e).__name__})"
            print(summary, file=sys.stderr)
            try:
                env.notifier.notify(summary, "The clipboard may be unchanged; see the journal.")
            except Exception:
                pass
            return app.FAILURE
    if args.command == "list":
        from fix_in_clipboard.gnome_clipboard import gtk_problem

        return app.list_config(terminal_environment(), sys.stdout, gtk_problem())
    if args.command == "shortcuts":
        return app.shortcuts(terminal_environment(), sys.stdout, executable())
    return 2


if __name__ == "__main__":
    sys.exit(main())
