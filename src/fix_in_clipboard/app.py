"""Run and Undo: all the policy from the user stories, behind two entry points.

The CLI subcommands call these with real dependencies; tests call them with an
in-memory clipboard and a recording notifier.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, TextIO

from fix_in_clipboard import config as configuration
from fix_in_clipboard.clipboard import Clipboard, Text
from fix_in_clipboard.providers import GROUND_RULES, ProviderError, client_for

OK = 0
FAILURE = 1


@dataclass
class Environment:
    config_dir: Path
    runtime_dir: Path | None
    env: Mapping[str, str]
    clipboard: Clipboard
    notifier: object
    stderr: TextIO


def run(prompt_name: str, environment: Environment) -> int:
    """One Run of the named Prompt. Returns the process exit code."""
    out = environment.stderr
    try:
        cfg = configuration.load(environment.config_dir, environment.env)
    except configuration.ConfigError as e:
        print(f"fix-in-clipboard: configuration error: {e}", file=out)
        return FAILURE
    instruction = cfg.prompts.get(prompt_name)
    if instruction is None:
        print(f"fix-in-clipboard: unknown Prompt {prompt_name!r}", file=out)
        return FAILURE

    clip = environment.clipboard.read()
    if not isinstance(clip, Text) or not clip.text:
        print("fix-in-clipboard: the clipboard holds no text", file=out)
        return FAILURE

    rewrite = client_for(cfg.provider)
    try:
        reply = rewrite(instruction, GROUND_RULES, clip.text, cfg.timeout)
    except ProviderError as e:
        print(f"fix-in-clipboard: {e}", file=out)
        return FAILURE

    if not environment.clipboard.write(reply):
        print("fix-in-clipboard: could not write the clipboard", file=out)
        return FAILURE
    return OK
