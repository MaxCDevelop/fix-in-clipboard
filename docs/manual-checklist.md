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

## Refusals and failures

- [ ] Clear the clipboard (for example log in fresh), press the Shortcut: a
      "clipboard is empty" notification; nothing is sent.
- [ ] Copy an image (Screenshot tool, "copy to clipboard"), press the Shortcut:
      an "image" notification; the image still pastes afterwards.
- [ ] Simulate no Xwayland from a terminal with `env -u DISPLAY fix-in-clipboard run fix`:
      a "Clipboard unavailable" notification naming Xwayland; exit code 1;
      clipboard unchanged. If you can, repeat in a session with Xwayland disabled.
- [ ] Set `notify_on_success = true`: a successful Run shows "Clipboard ready".

## Undo

Bind `fix-in-clipboard undo` to its own Shortcut, and a second Prompt (for
example `translate-en`) to another.

- [ ] Copy text, run "fix", then "translate-en". Press Undo and paste: the fixed
      text. Press Undo again and paste: the text from before "fix". Press Undo a
      third time: "Nothing to undo"; the clipboard is unchanged.
- [ ] Run "fix", copy something else, press Undo: "Nothing to undo"; what you
      copied is still in the clipboard.

## Setup

- [ ] `fix-in-clipboard shortcuts` prints an absolute command per Prompt and for
      Undo; binding them as printed works.
- [ ] With `api_key_env` set in `~/.config/environment.d/` (after logging in
      again), a Run from a Shortcut finds the key.
- [ ] Break the configuration (for example remove `model`): a Run from a
      Shortcut notifies "Configuration error" naming `provider.model`.

## One process at a time

- [ ] Point `base_url` at a slow endpoint (or set `timeout = 30` against a
      stalled one), press the Run Shortcut twice quickly: the second press
      notifies "Refused: busy".
