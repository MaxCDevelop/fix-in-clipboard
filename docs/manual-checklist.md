# Manual checklist: GNOME clipboard adapter

The GTK adapter (`src/fix_in_clipboard/gnome_clipboard.py`) can't be tested
without a GNOME session. Run this on GNOME 46 Wayland (Ubuntu 24.04) after a
change to it, starting each step from a real custom **Shortcut**, not a terminal.

Setup: bind `fix-in-clipboard run fix` to a Shortcut (absolute path to the
executable). Have a native Wayland app (GNOME Text Editor) and an Xwayland app
(for example `xterm` or an app started with `GDK_BACKEND=x11`) open.

## Run

- [ ] Copy a misspelled sentence, press the Shortcut, paste at once into the
      Wayland app: the rewrite is pasted.
- [ ] Same, pasting into the Xwayland app.
- [ ] Copy text with umlauts, emoji and line breaks: the rewrite keeps them.
