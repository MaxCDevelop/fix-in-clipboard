# 09: Setup works from a Shortcut on the first try

**What to build:** A new user's first press of the **Shortcut** works, not just `list` in a terminal. Two traps from real use: the API key came from `~/.zshenv`, so `list` passed but every **Run** from a **Shortcut** failed with "environment variable OPENAI_API_KEY is not set"; and pipx installed with a Python that couldn't see the system's PyGObject, so every **Run** failed with "GTK 3 (PyGObject) is not installed".

See ticket 08; ADR 0002 (GTK 3 comes from the system).

**Blocked by:** 08

**Status:** resolved

- [x] `provider.api_key_command` (a list of strings, run without a shell) supplies the key, for example `secret-tool lookup ...` from the GNOME keyring; it is the default in a new configuration
- [x] Exactly one of `api_key`, `api_key_env`, `api_key_command`; setting two is a configuration error
- [x] A key command that is missing, fails, prints nothing, prints more than one line or times out is a configuration error naming `provider.api_key_command`; its output never appears in a message
- [x] `shortcuts` warns when the key comes from `api_key_env` that a **Shortcut** doesn't read shell startup files, and points to `api_key_command`
- [x] `list` checks that GTK 3 for Python loads; if not, it exits 1 and prints the install and pipx reinstall commands for the system Python; the **Run** error gives the same fix
- [x] README installs with `--system-site-packages --python /usr/bin/python3`, says that `pipx install --force` ignores `--python`, and has a table of key sources and whether each works from a **Shortcut**

## Comments

- 2026-12-17: Implemented in commit 245b49a on branch `setup-ergonomics`; 72 tests pass. Checked end to end with a real GNOME keyring entry in a clean, Shortcut-like environment. Marked resolved.
