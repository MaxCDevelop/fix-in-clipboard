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
pipx install --system-site-packages .
```

## Set up

1. `fix-in-clipboard list` creates a commented configuration on first use at
   `~/.config/fix-in-clipboard/config.toml` and shows what it holds. Set your
   **Provider** (`openai-compatible` or `anthropic`), **Model** and API key
   there, and add **Prompts** as `[prompts.<name>]` tables.
2. Prefer `api_key_env` over `api_key`. Shortcuts don't read `~/.bashrc`, so
   put the variable in `~/.config/environment.d/fix-in-clipboard.conf`
   (for example `OPENAI_API_KEY=sk-...`) and log out and in again.
3. `fix-in-clipboard shortcuts` prints the exact command line for each Prompt
   and for Undo, with the GNOME Settings steps to bind them.

## Commands

| Command | What it does | Exit code |
|---|---|---|
| `run <prompt>` | One **Run**: rewrite the clipboard text with the Prompt | 0 success or nothing to change, 1 failure, 2 refused |
| `undo` | Put back the text from before the newest Run | 0 done, 1 failure, 2 nothing to undo or busy |
| `list` | Show the Prompts and the Provider with its Model (never the key) | 0, or 1 on a configuration error |
| `shortcuts` | Print the command lines to bind | 0, or 1 on a configuration error |

Clipboard text is never logged. **Originals** for Undo live only in
`$XDG_RUNTIME_DIR/fix-in-clipboard/` (mode 0600) and are gone at logout.

## Develop

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -t .
```

Tests use only the standard library. The GNOME clipboard adapter is checked by
hand: see `docs/manual-checklist.md`.
