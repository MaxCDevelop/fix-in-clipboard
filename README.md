# fix-in-clipboard

Replace the clipboard text with an LLM's rewrite of it, from a GNOME keyboard
**Shortcut**. Copy text, press the Shortcut, paste. A separate Undo Shortcut
steps back through your Runs. See `GLOSSARY.md` for the terms and `docs/adr/`
for why it works this way.

## Install

Needs Python 3.11+, GNOME on Wayland with Xwayland enabled (the default), and
GTK 3 for Python from the system (on Ubuntu: `python3-gi` and
`gir1.2-gtk-3.0`, installed by default on GNOME).

```sh
pipx install --system-site-packages --python /usr/bin/python3 .
```

Both flags matter. GTK for Python can't be installed with pip: it comes from
the system packages, which only the system Python (`/usr/bin/python3`) can see.
Without `--python`, pipx may pick another Python (pyenv, a newer or older
version) and every Run fails with "PyGObject can't be loaded".
`fix-in-clipboard list` checks this. To switch an existing install to the
system Python, uninstall it first: `pipx install --force` ignores `--python`.

```sh
pipx uninstall fix-in-clipboard
pipx install --system-site-packages --python /usr/bin/python3 .
```

## Set up

1. Store the API key in the GNOME keyring (it asks for the key):

   ```sh
   secret-tool store --label="fix-in-clipboard" service fix-in-clipboard account api-key
   ```

2. `fix-in-clipboard list` creates a commented configuration on first use at
   `~/.config/fix-in-clipboard/config.toml` and checks it. Set your
   **Provider** (`openai-compatible` or `anthropic`) and **Model** there, and
   add **Prompts** as `[prompts.<name>]` tables. The default reads the key
   from the keyring with `api_key_command`; `list` fails until it is stored.
3. `fix-in-clipboard shortcuts` prints the exact command line for each Prompt
   and for Undo, with the GNOME Settings steps to bind them.

### Where the API key comes from

Set exactly one of these in `[provider]`:

| Key | Works from a Shortcut? |
|---|---|
| `api_key_command = ["secret-tool", "lookup", ...]` (default) | Yes: the command runs on every Run, without a shell |
| `api_key_env = "OPENAI_API_KEY"` | Only if the desktop session has the variable (`~/.config/environment.d/`, then log out and in). Not if `~/.bashrc`, `~/.zshrc` or `~/.zshenv` sets it: then `list` works in the terminal but the Shortcut fails with "environment variable ... is not set" |
| `api_key = "sk-..."` | Yes, but the key sits in a plain-text file |

`api_key_command` can be any command that prints only the key, such as
`["pass", "show", "llm/api-key"]`. Its output never appears in messages.

## Commands

| Command | What it does | Exit code |
|---|---|---|
| `run <prompt>` | One **Run**: rewrite the clipboard text with the Prompt | 0 success or nothing to change, 1 failure, 2 refused |
| `undo` | Put back the text from before the newest Run | 0 done, 1 failure, 2 nothing to undo or busy |
| `list` | Check the setup; show the Prompts and the Provider with its Model (never the key) | 0, or 1 on a configuration error or when GTK can't be loaded |
| `shortcuts` | Print the command lines to bind; warn if a Shortcut won't see the API key | 0, or 1 on a configuration error |

Clipboard text is never logged. **Originals** for Undo live only in
`$XDG_RUNTIME_DIR/fix-in-clipboard/` (mode 0600) and are gone at logout.

## Develop

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -t .
```

Tests use only the standard library. The GNOME clipboard adapter is checked by
hand: see `docs/manual-checklist.md`.
