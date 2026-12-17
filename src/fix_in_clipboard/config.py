"""Configuration: one TOML file in $XDG_CONFIG_HOME/fix-in-clipboard/."""

from __future__ import annotations

import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

CONFIG_FILE = "config.toml"

DEFAULT_CONFIG = '''\
# fix-in-clipboard configuration.
#
# Bind each Prompt to its own GNOME custom Shortcut; `fix-in-clipboard shortcuts`
# prints the command lines to use. `fix-in-clipboard list` checks this file.

# Seconds to wait for the Provider before the Run fails.
timeout = 30

# Clipboard texts longer than this many characters are refused, not sent.
max_chars = 20000

# Show a notification when a Run succeeds. "Nothing to change", refusals and
# failures always notify.
notify_on_success = false

# The one Provider every Prompt uses. There is no per-Prompt Provider or Model.
[provider]
# "openai-compatible" (OpenAI, Azure OpenAI, Open WebUI, LiteLLM, ...)
# or "anthropic".
kind = "openai-compatible"
base_url = "https://api.openai.com/v1"
model = "gpt-4o-mini"
# Where the API key comes from: set exactly one of the three below.
#
# 1. A command that prints the key (recommended). It runs without a shell, so
#    it works from a Shortcut, which doesn't read ~/.bashrc or ~/.zshrc.
#    Store the key in the GNOME keyring once with:
#      secret-tool store --label="fix-in-clipboard" service fix-in-clipboard account api-key
api_key_command = ["secret-tool", "lookup", "service", "fix-in-clipboard", "account", "api-key"]
#
# 2. An environment variable. A Shortcut only sees it if the desktop session
#    has it (~/.config/environment.d/), not if your shell sets it.
# api_key_env = "OPENAI_API_KEY"
#
# 3. The key itself (not recommended: this file is plain text).
# api_key = "sk-..."

# For Anthropic, replace the table above with:
# [provider]
# kind = "anthropic"
# model = "claude-opus-5-5"
# api_key_command = ["secret-tool", "lookup", "service", "fix-in-clipboard", "account", "api-key"]

# Prompts: one table per Prompt. The name after "prompts." is what you pass to
# `fix-in-clipboard run <name>`. Each Prompt has only an instruction; the fixed
# Ground rules (reply with only the text, keep the language and formatting)
# are always added.
[prompts.fix]
instruction = "Fix grammar, spelling and punctuation. Change nothing else."

# [prompts.formal]
# instruction = "Rewrite the text in a more formal tone."

# [prompts.translate-en]
# instruction = "Translate the text to English."
'''


class ConfigError(Exception):
    """The configuration is missing a key or has a bad value; the message names the key."""


@dataclass(frozen=True)
class ProviderConfig:
    kind: str
    base_url: str
    model: str
    api_key: str
    api_key_source: str  # where the key came from, safe to show; never the key
    api_key_from: str = "file"  # "file", "env" or "command"




@dataclass(frozen=True)
class Config:
    provider: ProviderConfig
    prompts: dict[str, str]
    timeout: float
    max_chars: int
    notify_on_success: bool


PROVIDER_KINDS = ("openai-compatible", "anthropic")
DEFAULT_BASE_URLS = {"anthropic": "https://api.anthropic.com"}


def config_path(config_dir: Path) -> Path:
    return config_dir / CONFIG_FILE


def ensure_default(config_dir: Path) -> Path:
    """Create the commented default configuration if there is none yet."""
    path = config_path(config_dir)
    if not path.exists():
        config_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(DEFAULT_CONFIG, encoding="utf-8")
    return path


def load(config_dir: Path, env: Mapping[str, str]) -> Config:
    """Read and validate the configuration, creating the default on first use."""
    path = ensure_default(config_dir)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path}: not valid TOML: {e}") from None
    except OSError as e:
        raise ConfigError(f"{path}: cannot read: {e.strerror}") from None
    return _validate(data, env)


TOP_LEVEL_KEYS = {"timeout", "max_chars", "notify_on_success", "provider", "prompts"}
PROVIDER_KEYS = {"kind", "base_url", "model", "api_key", "api_key_env", "api_key_command"}
KEY_SOURCES = ("api_key", "api_key_env", "api_key_command")
# How long api_key_command may take: a locked keyring can ask to be unlocked.
KEY_COMMAND_TIMEOUT = 60


def _reject_unknown(table: dict[str, Any], known: set[str], where: str) -> None:
    unknown = sorted(set(table) - known)
    if unknown:
        key = f"{where}.{unknown[0]}" if where else unknown[0]
        raise ConfigError(f"{key}: unknown key (known: {', '.join(sorted(known))})")


def _validate(data: dict[str, Any], env: Mapping[str, str]) -> Config:
    _reject_unknown(data, TOP_LEVEL_KEYS, "")
    timeout = _number(data, "timeout", 30)
    if timeout <= 0:
        raise ConfigError("timeout: must be greater than 0")
    max_chars = data.get("max_chars", 20000)
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or max_chars <= 0:
        raise ConfigError("max_chars: must be a whole number greater than 0")
    notify_on_success = data.get("notify_on_success", False)
    if not isinstance(notify_on_success, bool):
        raise ConfigError("notify_on_success: must be true or false")

    return Config(
        provider=_provider(data, env),
        prompts=_prompts(data),
        timeout=float(timeout),
        max_chars=max_chars,
        notify_on_success=notify_on_success,
    )


def _number(data: dict[str, Any], key: str, default: float) -> float:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{key}: must be a number")
    return float(value)


def _string(table: dict[str, Any], key: str, where: str) -> str:
    value = table.get(key)
    if value is None:
        raise ConfigError(f"{where}.{key}: missing")
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}.{key}: must be a non-empty string")
    return value


def _provider(data: dict[str, Any], env: Mapping[str, str]) -> ProviderConfig:
    table = data.get("provider")
    if table is None:
        raise ConfigError("provider: missing [provider] table")
    if not isinstance(table, dict):
        raise ConfigError("provider: must be a table")
    _reject_unknown(table, PROVIDER_KEYS, "provider")
    kind = _string(table, "kind", "provider")
    if kind not in PROVIDER_KINDS:
        raise ConfigError(
            f"provider.kind: unknown kind {kind!r}, expected one of: {', '.join(PROVIDER_KINDS)}"
        )
    if kind in DEFAULT_BASE_URLS and "base_url" not in table:
        base_url = DEFAULT_BASE_URLS[kind]
    else:
        base_url = _string(table, "base_url", "provider")
    model = _string(table, "model", "provider")
    api_key, source, origin = _api_key(table, env)
    return ProviderConfig(
        kind=kind,
        base_url=base_url,
        model=model,
        api_key=api_key,
        api_key_source=source,
        api_key_from=origin,
    )


def _api_key(table: dict[str, Any], env: Mapping[str, str]) -> tuple[str, str, str]:
    present = [key for key in KEY_SOURCES if key in table]
    if len(present) > 1:
        raise ConfigError(
            f"provider.{present[0]}: set only one of {', '.join(KEY_SOURCES)}"
            f" (found {', '.join(present)})"
        )
    if "api_key" in table:
        return _string(table, "api_key", "provider"), "api_key in the configuration file", "file"
    if "api_key_env" in table:
        name = _string(table, "api_key_env", "provider")
        key = env.get(name, "")
        if not key.strip():
            raise ConfigError(
                f"provider.api_key_env: environment variable {name} is not set or empty"
                " (a Shortcut doesn't see variables set in ~/.bashrc or ~/.zshrc;"
                " api_key_command avoids that)"
            )
        return key, f"environment variable {name}", "env"
    if "api_key_command" in table:
        argv = table["api_key_command"]
        if (
            not isinstance(argv, list)
            or not argv
            or not all(isinstance(a, str) and a for a in argv)
        ):
            raise ConfigError(
                "provider.api_key_command: must be a list of strings,"
                ' such as ["secret-tool", "lookup", "service", "fix-in-clipboard"]'
            )
        return _run_key_command(argv, env), f"command {argv[0]}", "command"
    raise ConfigError("provider.api_key: missing (set api_key_command, api_key_env or api_key)")


def _run_key_command(argv: list[str], env: Mapping[str, str]) -> str:
    """Run api_key_command and return what it printed. Its output never goes in a message."""
    where = f"provider.api_key_command: {argv[0]}"
    try:
        done = subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=KEY_COMMAND_TIMEOUT,
            env=dict(env),
        )
    except FileNotFoundError:
        raise ConfigError(f"{where}: command not found") from None
    except PermissionError:
        raise ConfigError(f"{where}: not executable") from None
    except subprocess.TimeoutExpired:
        raise ConfigError(f"{where}: gave no key within {KEY_COMMAND_TIMEOUT} s") from None
    except OSError as e:
        raise ConfigError(f"{where}: cannot start: {e.strerror}") from None
    if done.returncode != 0:
        raise ConfigError(
            f"{where}: exited with status {done.returncode} (is the key stored? see config.toml)"
        )
    key = done.stdout.strip()
    if not key:
        raise ConfigError(f"{where}: printed no key (is the key stored? see config.toml)")
    if "\n" in key:
        raise ConfigError(f"{where}: printed more than one line; it must print only the key")
    return key


def _prompts(data: dict[str, Any]) -> dict[str, str]:
    table = data.get("prompts", {})
    if not isinstance(table, dict):
        raise ConfigError("prompts: must be a table of [prompts.<name>] tables")
    prompts: dict[str, str] = {}
    for name, prompt in table.items():
        where = f"prompts.{name}"
        if not isinstance(prompt, dict):
            raise ConfigError(f"{where}: must be a table with an instruction")
        unknown = set(prompt) - {"instruction"}
        if unknown:
            raise ConfigError(
                f"{where}.{sorted(unknown)[0]}: unknown key (a Prompt has only an instruction)"
            )
        prompts[name] = _string(prompt, "instruction", where)
    return prompts
