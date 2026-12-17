# fix-in-clipboard

Replace the clipboard text with an LLM's rewrite of it, from a GNOME keyboard
**Shortcut**. Copy text, press the Shortcut, paste. See `GLOSSARY.md` for the
terms and `docs/adr/` for why it works this way.

## Install

Needs Python 3.11+ and GTK 3 for Python from the system (on Ubuntu:
`python3-gi` and `gir1.2-gtk-3.0`, installed by default on GNOME). GNOME on
Wayland with Xwayland enabled (the default).

```sh
pipx install --system-site-packages .
```

## Use

```sh
fix-in-clipboard run fix      # one Run of the "fix" Prompt; bind this to a Shortcut
```

The first use creates a commented configuration at
`~/.config/fix-in-clipboard/config.toml`. Set your Provider there.

## Develop

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -t .
```

The GNOME clipboard adapter is checked by hand: see `docs/manual-checklist.md`.
