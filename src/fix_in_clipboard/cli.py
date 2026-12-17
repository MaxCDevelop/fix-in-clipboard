"""Command line: the subcommands a GNOME Shortcut (or the user, for setup) starts."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

from fix_in_clipboard import app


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


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="fix-in-clipboard",
        description="Replace the clipboard text with an LLM's rewrite of it.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="rewrite the clipboard text with a Prompt (bind to a Shortcut)")
    run.add_argument("prompt", help="name of the Prompt, as in [prompts.<name>]")
    sub.add_parser("undo", help="put back the text from before the newest Run (bind to a Shortcut)")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "run":
        return app.run(args.prompt, environment())
    if args.command == "undo":
        return app.undo(environment())
    return 2


if __name__ == "__main__":
    sys.exit(main())
